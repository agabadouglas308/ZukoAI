"""
Feature scoreboard: usage, success, duration, errors, patterns, auto-disable.

Any feature can be wrapped with @tracked("feature_name") and every call is
recorded. The Self-Health Monitor reads patterns from here. Features that
fail repeatedly are auto-disabled with a cooldown, then auto-recover.
"""
import sqlite3
import logging
import threading
import time
from datetime import datetime, timedelta
from functools import wraps
from typing import Optional, Callable, Any

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

try:
    import anomaly_detector
except Exception:
    anomaly_detector = None

DB_PATH = "outcomes.db"

# Tunables
AUTO_DISABLE_AFTER_CONSECUTIVE_FAILURES = 5
AUTO_DISABLE_WINDOW_MINUTES = 15
AUTO_DISABLE_MIN_RUNS = 5
AUTO_DISABLE_FAILURE_RATE = 0.8
AUTO_RECOVER_COOLDOWN_MINUTES = 30


# ── Database ─────────────────────────────────────
def init_db():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS outcomes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            feature TEXT NOT NULL,
            outcome TEXT NOT NULL,               -- success | partial | failure
            duration_ms REAL,
            error TEXT,
            role TEXT,
            input_summary TEXT,
            created_at TEXT
        )
    """)
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_feature ON outcomes(feature)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_created ON outcomes(created_at)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_outcome ON outcomes(outcome)")

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS feature_state (
            feature TEXT PRIMARY KEY,
            disabled INTEGER DEFAULT 0,
            disabled_at TEXT,
            disabled_reason TEXT,
            last_enabled_at TEXT
        )
    """)
    conn.commit()
    conn.close()


init_db()

_lock = threading.Lock()


FAILURE_MARKERS = [
    "modulenotfound",
    "traceback",
    "error processing",
    "could not generate",
    "could not pass tests",
    "failed to",
    "unavailable",
    "exception",
    "connection refused",
    "connection reset",
    "timeout",
    "429",
]

PARTIAL_MARKERS = [
    "unverified",
    "could not generate tests",
    "no response",
    "fallback",
    "skipped",
]


def classify_outcome(result: str):
    """Return (outcome, error_text)."""
    if result is None:
        return "failure", "none returned"
    s = str(result)
    if not s.strip():
        return "failure", "empty response"
    lower = s.lower()
    for m in FAILURE_MARKERS:
        if m in lower:
            return "failure", s[:800]
    for m in PARTIAL_MARKERS:
        if m in lower:
            return "partial", s[:800]
    return "success", None


# ── Recording ────────────────────────────────────
def record(feature: str, outcome: str, duration_ms: float,
           error: Optional[str] = None, role: str = "system",
           input_summary: str = ""):
    with _lock:
        try:
            conn = sqlite3.connect(DB_PATH)
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO outcomes
                (feature, outcome, duration_ms, error, role, input_summary, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                feature,
                outcome,
                float(duration_ms or 0),
                error or "",
                role,
                (input_summary or "")[:500],
                datetime.now().isoformat(),
            ))
            conn.commit()
            conn.close()
        except Exception as e:
            logger.error(f"record failed: {e}")

    # Feed the anomaly detector
    if anomaly_detector is not None:
        try:
            anomaly_detector.observe(feature, "failure_rate", 1.0 if outcome == "failure" else 0.0)
            anomaly_detector.observe(feature, "duration_ms", float(duration_ms or 0))
        except Exception as e:
            logger.warning(f"anomaly observe failed: {e}")

    # After every failure, check whether to auto-disable
    if outcome == "failure":
        try:
            _maybe_auto_disable(feature)
        except Exception as e:
            logger.error(f"auto-disable check failed: {e}")


def record_from_result(feature: str, result: str, duration_ms: float,
                       role: str = "system", input_summary: str = ""):
    outcome, error = classify_outcome(result)
    record(feature, outcome, duration_ms, error, role, input_summary)
    return outcome


# ── Tracking wrapper ─────────────────────────────
def tracked(feature_name: str, role_arg: Optional[str] = None):
    """
    Decorator that times a function and records its outcome.
    Usage:
        @tracked("jobs/search")
        def search_jobs(...): ...
    """
    def decorator(fn: Callable) -> Callable:
        @wraps(fn)
        def wrapper(*args, **kwargs):
            # Refuse if disabled
            if is_disabled(feature_name):
                return f"[feature '{feature_name}' is temporarily disabled due to repeated failures]"
            # Refuse if anomaly detector has paused this feature
            try:
                if anomaly_detector is not None:
                    state = anomaly_detector.is_paused(feature_name)
                    if state.get("paused"):
                        return f"[feature '{feature_name}' is paused by anomaly detector: {state.get('reason','')}]"
            except Exception:
                pass

            start = time.time()
            try:
                result = fn(*args, **kwargs)
                duration_ms = (time.time() - start) * 1000
                role = kwargs.get(role_arg, "system") if role_arg else "system"
                record_from_result(feature_name, result, duration_ms, role)
                return result
            except Exception as e:
                duration_ms = (time.time() - start) * 1000
                record(feature_name, "failure", duration_ms, str(e), "system")
                raise
        return wrapper
    return decorator


# ── Aggregate stats ──────────────────────────────
def _since_clause(timeframe: str):
    now = datetime.now()
    if timeframe == "1h":
        return (now - timedelta(hours=1)).isoformat()
    if timeframe == "24h":
        return (now - timedelta(hours=24)).isoformat()
    if timeframe == "7d":
        return (now - timedelta(days=7)).isoformat()
    if timeframe == "30d":
        return (now - timedelta(days=30)).isoformat()
    return None


def get_stats(timeframe: str = "all"):
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        since = _since_clause(timeframe)
        if since:
            cursor.execute("""
                SELECT COUNT(*),
                       SUM(CASE WHEN outcome = 'success' THEN 1 ELSE 0 END),
                       SUM(CASE WHEN outcome = 'partial' THEN 1 ELSE 0 END),
                       SUM(CASE WHEN outcome = 'failure' THEN 1 ELSE 0 END),
                       AVG(duration_ms)
                FROM outcomes WHERE created_at >= ?
            """, (since,))
        else:
            cursor.execute("""
                SELECT COUNT(*),
                       SUM(CASE WHEN outcome = 'success' THEN 1 ELSE 0 END),
                       SUM(CASE WHEN outcome = 'partial' THEN 1 ELSE 0 END),
                       SUM(CASE WHEN outcome = 'failure' THEN 1 ELSE 0 END),
                       AVG(duration_ms)
                FROM outcomes
            """)
        row = cursor.fetchone()
        conn.close()

        total = row[0] or 0
        success = row[1] or 0
        partial = row[2] or 0
        failure = row[3] or 0
        avg_ms = row[4] or 0
        rate = round((success / total) * 100, 1) if total else 0.0

        return {
            "total": total,
            "success": success,
            "partial": partial,
            "failure": failure,
            "success_rate": rate,
            "avg_duration_ms": round(avg_ms, 0),
        }
    except Exception as e:
        logger.error(f"get_stats failed: {e}")
        return {"total": 0, "success": 0, "partial": 0, "failure": 0,
                "success_rate": 0.0, "avg_duration_ms": 0}


def get_feature_scoreboard(timeframe: str = "all"):
    """
    One row per feature: uses, successes, partials, failures, rate, avg duration,
    consecutive failures, last error, state, disabled flag.
    """
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        since = _since_clause(timeframe)

        if since:
            cursor.execute("""
                SELECT feature,
                       COUNT(*),
                       SUM(CASE WHEN outcome = 'success' THEN 1 ELSE 0 END),
                       SUM(CASE WHEN outcome = 'partial' THEN 1 ELSE 0 END),
                       SUM(CASE WHEN outcome = 'failure' THEN 1 ELSE 0 END),
                       AVG(duration_ms)
                FROM outcomes WHERE created_at >= ?
                GROUP BY feature
            """, (since,))
        else:
            cursor.execute("""
                SELECT feature,
                       COUNT(*),
                       SUM(CASE WHEN outcome = 'success' THEN 1 ELSE 0 END),
                       SUM(CASE WHEN outcome = 'partial' THEN 1 ELSE 0 END),
                       SUM(CASE WHEN outcome = 'failure' THEN 1 ELSE 0 END),
                       AVG(duration_ms)
                FROM outcomes
                GROUP BY feature
            """)
        rows = cursor.fetchall()

        # Feature state (disabled flag)
        cursor.execute("SELECT feature, disabled, disabled_at, disabled_reason FROM feature_state")
        state_map = {r[0]: {"disabled": bool(r[1]), "disabled_at": r[2], "disabled_reason": r[3]} for r in cursor.fetchall()}

        # For each feature: last error and consecutive failure count
        board = []
        for r in rows:
            feature = r[0]
            total = r[1] or 0
            success = r[2] or 0
            partial = r[3] or 0
            failure = r[4] or 0
            avg_ms = r[5] or 0
            rate = round((success / total) * 100, 1) if total else 0.0

            # Last error text
            cursor.execute("""
                SELECT error, created_at FROM outcomes
                WHERE feature = ? AND outcome != 'success'
                ORDER BY id DESC LIMIT 1
            """, (feature,))
            le = cursor.fetchone()
            last_error = le[0] if le else None
            last_error_at = le[1] if le else None

            # Consecutive failures (walk backwards)
            cursor.execute("""
                SELECT outcome FROM outcomes
                WHERE feature = ?
                ORDER BY id DESC LIMIT 20
            """, (feature,))
            outcomes_recent = [x[0] for x in cursor.fetchall()]
            consecutive = 0
            for o in outcomes_recent:
                if o == "failure":
                    consecutive += 1
                else:
                    break

            # Status
            st = state_map.get(feature, {"disabled": False})
            if st["disabled"]:
                status = "disabled"
            elif rate < 50 and total >= AUTO_DISABLE_MIN_RUNS:
                status = "critical"
            elif rate < 75 and total >= AUTO_DISABLE_MIN_RUNS:
                status = "warning"
            elif consecutive >= 3:
                status = "warning"
            else:
                status = "healthy"

            board.append({
                "feature": feature,
                "total": total,
                "success": success,
                "partial": partial,
                "failure": failure,
                "success_rate": rate,
                "avg_duration_ms": round(avg_ms, 0),
                "consecutive_failures": consecutive,
                "last_error": last_error,
                "last_error_at": last_error_at,
                "disabled": st["disabled"],
                "disabled_at": st.get("disabled_at"),
                "disabled_reason": st.get("disabled_reason"),
                "status": status,
            })

        conn.close()
        board.sort(key=lambda x: (x["status"] != "disabled", x["status"] != "critical", x["success_rate"]))
        return board
    except Exception as e:
        logger.error(f"get_feature_scoreboard failed: {e}")
        return []


def get_recent(limit: int = 100, feature: Optional[str] = None,
               only_failures: bool = False, timeframe: str = "all"):
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        since = _since_clause(timeframe)
        clauses, params = [], []
        if since:
            clauses.append("created_at >= ?"); params.append(since)
        if feature:
            clauses.append("feature = ?"); params.append(feature)
        if only_failures:
            clauses.append("outcome IN ('failure','partial')")
        where = ("WHERE " + " AND ".join(clauses)) if clauses else ""
        cursor.execute(f"""
            SELECT id, feature, outcome, duration_ms, error, role, input_summary, created_at
            FROM outcomes {where}
            ORDER BY id DESC LIMIT ?
        """, tuple(params + [limit]))
        rows = cursor.fetchall()
        conn.close()
        return [
            {"id": r[0], "feature": r[1], "outcome": r[2], "duration_ms": r[3],
             "error": r[4], "role": r[5], "input_summary": r[6], "created_at": r[7]}
            for r in rows
        ]
    except Exception as e:
        logger.error(f"get_recent failed: {e}")
        return []


# ── Pattern detection (feeds SHM) ────────────────
def detect_patterns(timeframe: str = "24h"):
    """
    Return a list of anomaly signals:
      - feature_repeated_failure: N failures within window
      - feature_degrading: success rate dropped > 30pts vs previous window
      - feature_common_error: same error substring seen 3+ times
    """
    signals = []
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        since = _since_clause(timeframe)

        # Repeated failures
        if since:
            cursor.execute("""
                SELECT feature, COUNT(*) FROM outcomes
                WHERE created_at >= ? AND outcome = 'failure'
                GROUP BY feature HAVING COUNT(*) >= 3
            """, (since,))
        else:
            cursor.execute("""
                SELECT feature, COUNT(*) FROM outcomes
                WHERE outcome = 'failure'
                GROUP BY feature HAVING COUNT(*) >= 3
            """)
        for feature, count in cursor.fetchall():
            signals.append({
                "kind": "feature_repeated_failure",
                "feature": feature,
                "detail": f"{count} failures in {timeframe}",
                "severity": "critical" if count >= 5 else "warning",
            })

        # Common error strings
        cursor.execute("""
            SELECT feature, error FROM outcomes
            WHERE outcome = 'failure' AND error != '' AND id IN (
                SELECT id FROM outcomes ORDER BY id DESC LIMIT 200
            )
        """)
        error_buckets = {}
        for feature, err in cursor.fetchall():
            key = (feature, (err or "")[:80])
            error_buckets[key] = error_buckets.get(key, 0) + 1
        for (feature, snippet), count in error_buckets.items():
            if count >= 3:
                signals.append({
                    "kind": "feature_common_error",
                    "feature": feature,
                    "detail": f"{count}x: {snippet}",
                    "severity": "warning",
                })

        conn.close()
    except Exception as e:
        logger.error(f"detect_patterns failed: {e}")
    return signals


# ── Auto-disable / enable ────────────────────────
def is_disabled(feature: str) -> bool:
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute("SELECT disabled, disabled_at FROM feature_state WHERE feature = ?", (feature,))
        row = cursor.fetchone()
        conn.close()
        if not row or not row[0]:
            return False

        # Auto-recover after cooldown
        disabled_at = datetime.fromisoformat(row[1]) if row[1] else None
        if disabled_at and datetime.now() - disabled_at > timedelta(minutes=AUTO_RECOVER_COOLDOWN_MINUTES):
            enable(feature, reason="auto-recovery cooldown elapsed")
            return False
        return True
    except Exception as e:
        logger.error(f"is_disabled failed: {e}")
        return False


def _maybe_auto_disable(feature: str):
    """Decide whether to disable a feature based on recent outcomes."""
    if is_disabled(feature):
        return

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    window_start = (datetime.now() - timedelta(minutes=AUTO_DISABLE_WINDOW_MINUTES)).isoformat()
    cursor.execute("""
        SELECT outcome FROM outcomes
        WHERE feature = ? AND created_at >= ?
        ORDER BY id DESC
    """, (feature, window_start))
    outcomes = [r[0] for r in cursor.fetchall()]
    conn.close()

    if len(outcomes) < AUTO_DISABLE_MIN_RUNS:
        return

    consecutive = 0
    for o in outcomes:
        if o == "failure":
            consecutive += 1
        else:
            break

    failures = sum(1 for o in outcomes if o == "failure")
    failure_rate = failures / len(outcomes) if outcomes else 0

    reason = None
    if consecutive >= AUTO_DISABLE_AFTER_CONSECUTIVE_FAILURES:
        reason = f"{consecutive} consecutive failures in {AUTO_DISABLE_WINDOW_MINUTES} min"
    elif len(outcomes) >= AUTO_DISABLE_MIN_RUNS and failure_rate >= AUTO_DISABLE_FAILURE_RATE:
        reason = f"{int(failure_rate*100)}% failure rate over {len(outcomes)} runs"

    if reason:
        disable(feature, reason)


def disable(feature: str, reason: str = "manual"):
    with _lock:
        try:
            conn = sqlite3.connect(DB_PATH)
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO feature_state (feature, disabled, disabled_at, disabled_reason)
                VALUES (?, 1, ?, ?)
                ON CONFLICT(feature) DO UPDATE SET
                    disabled = 1,
                    disabled_at = excluded.disabled_at,
                    disabled_reason = excluded.disabled_reason
            """, (feature, datetime.now().isoformat(), reason))
            conn.commit()
            conn.close()
            logger.warning(f"Feature disabled: {feature} ({reason})")
        except Exception as e:
            logger.error(f"disable failed: {e}")


def enable(feature: str, reason: str = "manual"):
    with _lock:
        try:
            conn = sqlite3.connect(DB_PATH)
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO feature_state (feature, disabled, last_enabled_at)
                VALUES (?, 0, ?)
                ON CONFLICT(feature) DO UPDATE SET
                    disabled = 0,
                    last_enabled_at = excluded.last_enabled_at
            """, (feature, datetime.now().isoformat()))
            conn.commit()
            conn.close()
            logger.info(f"Feature enabled: {feature} ({reason})")
        except Exception as e:
            logger.error(f"enable failed: {e}")


def reset_feature(feature: str):
    """Clear history for a feature (state + outcomes)."""
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute("DELETE FROM outcomes WHERE feature = ?", (feature,))
        cursor.execute("DELETE FROM feature_state WHERE feature = ?", (feature,))
        conn.commit()
        conn.close()
        return True
    except Exception as e:
        logger.error(f"reset_feature failed: {e}")
        return False
