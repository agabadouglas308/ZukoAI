"""
Anomaly Detection Engine.

Learns the statistical baseline for each (feature, metric) pair and
raises an alert when new samples deviate. Repeated anomalies pause the
feature until it is resumed manually or the cooldown elapses.
"""
import sqlite3
import math
import logging
import threading
from datetime import datetime, timedelta
from typing import Optional, List, Dict, Any

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

DB_PATH = "anomaly.db"

LEARNING_PHASE_SAMPLES = 30
Z_THRESHOLD = 3.0
ANOMALY_WINDOW_MINUTES = 10
ANOMALY_COUNT_TO_PAUSE = 3
BASELINE_ALPHA = 0.05
PAUSE_DURATION_MINUTES = 30

_lock = threading.RLock()


def init_db():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS baselines (
            feature TEXT NOT NULL,
            metric TEXT NOT NULL,
            mean REAL DEFAULT 0,
            std REAL DEFAULT 0,
            sample_count INTEGER DEFAULT 0,
            last_value REAL DEFAULT 0,
            last_updated TEXT,
            PRIMARY KEY (feature, metric)
        )
    """)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS samples (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            feature TEXT NOT NULL,
            metric TEXT NOT NULL,
            value REAL NOT NULL,
            z_score REAL,
            anomaly INTEGER DEFAULT 0,
            created_at TEXT
        )
    """)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS alerts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            feature TEXT NOT NULL,
            metric TEXT NOT NULL,
            observed REAL,
            baseline_mean REAL,
            baseline_std REAL,
            z_score REAL,
            detail TEXT,
            status TEXT DEFAULT 'open',
            created_at TEXT,
            resolved_at TEXT
        )
    """)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS pauses (
            feature TEXT PRIMARY KEY,
            reason TEXT,
            paused_at TEXT,
            until TEXT
        )
    """)
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_samples_feature ON samples(feature, metric)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_alerts_status ON alerts(status)")
    conn.commit()
    conn.close()


init_db()


def _now() -> str:
    return datetime.now().isoformat()


def _within_window(iso_ts: str, minutes: int) -> bool:
    try:
        t = datetime.fromisoformat(iso_ts)
    except Exception:
        return False
    return datetime.now() - t <= timedelta(minutes=minutes)


# ── Baseline updates ────────────────────────────
def _update_baseline(cursor, feature: str, metric: str, value: float):
    cursor.execute("""
        SELECT mean, std, sample_count FROM baselines
        WHERE feature = ? AND metric = ?
    """, (feature, metric))
    row = cursor.fetchone()
    if not row:
        cursor.execute("""
            INSERT INTO baselines (feature, metric, mean, std, sample_count, last_value, last_updated)
            VALUES (?, ?, ?, 0, 1, ?, ?)
        """, (feature, metric, value, value, _now()))
        return None  # still learning

    mean, std, n = row
    n_new = n + 1

    if n_new <= LEARNING_PHASE_SAMPLES:
        # simple running mean and std during learning phase
        new_mean = (mean * n + value) / n_new
        new_std = math.sqrt(((std ** 2) * n + (value - new_mean) ** 2) / n_new) if n_new > 1 else 0
    else:
        # exponential moving average once we have enough samples
        new_mean = mean * (1 - BASELINE_ALPHA) + value * BASELINE_ALPHA
        new_std = std * (1 - BASELINE_ALPHA) + abs(value - new_mean) * BASELINE_ALPHA

    cursor.execute("""
        UPDATE baselines SET mean = ?, std = ?, sample_count = ?, last_value = ?, last_updated = ?
        WHERE feature = ? AND metric = ?
    """, (new_mean, new_std, n_new, value, _now(), feature, metric))

    return {"mean": mean, "std": std, "sample_count": n}


# ── Detection ───────────────────────────────────
def _z_score(value: float, mean: float, std: float) -> float:
    if std < 1e-9:
        # when the baseline has no variance, use relative distance
        if mean == 0:
            return 0.0 if value == 0 else float("inf")
        return (value - mean) / (abs(mean) * 0.1)
    return (value - mean) / std


def _count_recent_anomalies(cursor, feature: str, metric: str) -> int:
    cursor.execute("""
        SELECT created_at FROM samples
        WHERE feature = ? AND metric = ? AND anomaly = 1
        ORDER BY id DESC LIMIT 100
    """, (feature, metric))
    rows = cursor.fetchall()
    count = 0
    for (ts,) in rows:
        if _within_window(ts, ANOMALY_WINDOW_MINUTES):
            count += 1
        else:
            break
    return count


def _raise_alert(cursor, feature, metric, observed, mean, std, z, detail):
    cursor.execute("""
        INSERT INTO alerts (feature, metric, observed, baseline_mean, baseline_std,
                            z_score, detail, status, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, 'open', ?)
    """, (feature, metric, observed, mean, std, z, detail, _now()))
    logger.warning(f"ANOMALY: {feature}/{metric} observed={observed:.2f} z={z:.2f} {detail}")


def _maybe_pause(cursor, feature: str, metric: str, reason: str):
    cursor.execute("SELECT 1 FROM pauses WHERE feature = ?", (feature,))
    if cursor.fetchone():
        return  # already paused
    until = (datetime.now() + timedelta(minutes=PAUSE_DURATION_MINUTES)).isoformat()
    cursor.execute("""
        INSERT INTO pauses (feature, reason, paused_at, until)
        VALUES (?, ?, ?, ?)
    """, (feature, reason, _now(), until))
    logger.warning(f"ANOMALY: paused {feature} for {PAUSE_DURATION_MINUTES} min: {reason}")


# ── Public API ──────────────────────────────────
def observe(feature: str, metric: str, value: float) -> Dict[str, Any]:
    """Record one sample for (feature, metric). Returns detection info."""
    with _lock:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()

        baseline = _update_baseline(cursor, feature, metric, value)

        anomaly = 0
        z = 0.0
        detail = ""

        if baseline and baseline["sample_count"] >= LEARNING_PHASE_SAMPLES:
            z = _z_score(value, baseline["mean"], baseline["std"])
            if abs(z) > Z_THRESHOLD:
                anomaly = 1
                detail = (
                    f"observed {value:.2f}, baseline mean {baseline['mean']:.2f} "
                    f"std {baseline['std']:.2f}, z={z:.2f}"
                )
                _raise_alert(cursor, feature, metric, value,
                             baseline["mean"], baseline["std"], z, detail)
                recent = _count_recent_anomalies(cursor, feature, metric)
                if recent >= ANOMALY_COUNT_TO_PAUSE:
                    _maybe_pause(cursor, feature, metric,
                                 f"{recent} anomalies in {ANOMALY_WINDOW_MINUTES} min on {metric}")

        cursor.execute("""
            INSERT INTO samples (feature, metric, value, z_score, anomaly, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (feature, metric, value, z, anomaly, _now()))

        conn.commit()
        conn.close()

        return {"feature": feature, "metric": metric, "value": value,
                "z_score": z, "anomaly": bool(anomaly), "detail": detail}


def counter(feature: str, counter_name: str, value: float):
    """Shortcut for custom counters like 'jobs_scheduled_per_alarm'."""
    return observe(feature, f"counter/{counter_name}", float(value))


# ── Pause gate ──────────────────────────────────
def _expire_pauses():
    with _lock:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        now = _now()
        cursor.execute("DELETE FROM pauses WHERE until <= ?", (now,))
        conn.commit()
        conn.close()


def is_paused(feature: str) -> Dict[str, Any]:
    """Return {'paused': bool, 'reason': str, 'until': str}."""
    _expire_pauses()
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT reason, until FROM pauses WHERE feature = ?", (feature,))
    row = cursor.fetchone()
    conn.close()
    if not row:
        return {"paused": False}
    return {"paused": True, "reason": row[0], "until": row[1]}


def pause(feature: str, reason: str = "manual", minutes: int = PAUSE_DURATION_MINUTES):
    with _lock:
        until = (datetime.now() + timedelta(minutes=minutes)).isoformat()
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO pauses (feature, reason, paused_at, until) VALUES (?, ?, ?, ?)
            ON CONFLICT(feature) DO UPDATE SET reason = excluded.reason,
                                                paused_at = excluded.paused_at,
                                                until = excluded.until
        """, (feature, reason, _now(), until))
        conn.commit()
        conn.close()
    return {"status": "paused", "feature": feature, "until": until}


def resume(feature: str):
    with _lock:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute("DELETE FROM pauses WHERE feature = ?", (feature,))
        cursor.execute("""
            UPDATE alerts SET status = 'resolved', resolved_at = ?
            WHERE feature = ? AND status = 'open'
        """, (_now(), feature))
        conn.commit()
        conn.close()
    return {"status": "resumed", "feature": feature}


# ── Listings ────────────────────────────────────
def list_baselines() -> List[Dict[str, Any]]:
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        SELECT feature, metric, mean, std, sample_count, last_value, last_updated
        FROM baselines ORDER BY feature, metric
    """)
    rows = cursor.fetchall()
    conn.close()
    return [{"feature": r[0], "metric": r[1], "mean": r[2], "std": r[3],
             "sample_count": r[4], "last_value": r[5], "last_updated": r[6]}
            for r in rows]


def list_alerts(status: str = "open", limit: int = 50) -> List[Dict[str, Any]]:
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    if status == "all":
        cursor.execute("""
            SELECT id, feature, metric, observed, baseline_mean, baseline_std,
                   z_score, detail, status, created_at, resolved_at
            FROM alerts ORDER BY id DESC LIMIT ?
        """, (limit,))
    else:
        cursor.execute("""
            SELECT id, feature, metric, observed, baseline_mean, baseline_std,
                   z_score, detail, status, created_at, resolved_at
            FROM alerts WHERE status = ? ORDER BY id DESC LIMIT ?
        """, (status, limit))
    rows = cursor.fetchall()
    conn.close()
    return [{"id": r[0], "feature": r[1], "metric": r[2], "observed": r[3],
             "baseline_mean": r[4], "baseline_std": r[5], "z_score": r[6],
             "detail": r[7], "status": r[8], "created_at": r[9],
             "resolved_at": r[10]} for r in rows]


def list_paused() -> List[Dict[str, Any]]:
    _expire_pauses()
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT feature, reason, paused_at, until FROM pauses ORDER BY paused_at DESC")
    rows = cursor.fetchall()
    conn.close()
    return [{"feature": r[0], "reason": r[1], "paused_at": r[2], "until": r[3]}
            for r in rows]


def clear_all():
    with _lock:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute("DELETE FROM samples")
        cursor.execute("DELETE FROM alerts")
        cursor.execute("DELETE FROM baselines")
        cursor.execute("DELETE FROM pauses")
        conn.commit()
        conn.close()
    return {"status": "cleared"}
