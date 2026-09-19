"""
Prompt Lab: A/B testing for system prompts.

Each feature has a set of variants. `use_prompt` returns the variant to use.
`log_result` records outcomes tied to that variant.
`evaluate` promotes the winner when evidence is conclusive.
"""
import sqlite3
import logging
import random
import time
from datetime import datetime
from typing import Optional, Tuple, List, Dict, Any
from groq import Groq
from config import GROQ_API_KEY

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

groq_client = Groq(api_key=GROQ_API_KEY)
MODEL = "qwen/qwen3.8-27b"
DB_PATH = "prompt_lab.db"

MIN_SAMPLES_PER_VARIANT = 10
MIN_RELATIVE_IMPROVEMENT = 0.10
MAX_VARIANTS_PER_FEATURE = 4


def init_db():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS variants (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            feature TEXT NOT NULL,
            variant_name TEXT NOT NULL,
            prompt_text TEXT NOT NULL,
            status TEXT DEFAULT 'active',
            traffic_weight REAL DEFAULT 1.0,
            created_at TEXT,
            UNIQUE(feature, variant_name)
        )
    """)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS variant_outcomes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            feature TEXT NOT NULL,
            variant_name TEXT NOT NULL,
            success INTEGER NOT NULL,
            duration_ms REAL,
            role TEXT,
            created_at TEXT
        )
    """)
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_feature_variant ON variant_outcomes(feature, variant_name)")
    conn.commit()
    conn.close()


init_db()


def register(feature: str, variant_name: str, prompt_text: str,
             traffic_weight: float = 1.0) -> bool:
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute("""
            INSERT OR IGNORE INTO variants
            (feature, variant_name, prompt_text, status, traffic_weight, created_at)
            VALUES (?, ?, ?, 'active', ?, ?)
        """, (feature, variant_name, prompt_text, float(traffic_weight),
              datetime.now().isoformat()))
        conn.commit()
        conn.close()
        return True
    except Exception as e:
        logger.error(f"register failed: {e}")
        return False


def _list_active_variants(feature: str) -> List[Dict[str, Any]]:
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        SELECT variant_name, prompt_text, status, traffic_weight
        FROM variants WHERE feature = ? AND status = 'active'
    """, (feature,))
    rows = cursor.fetchall()
    conn.close()
    return [
        {"variant_name": r[0], "prompt_text": r[1], "status": r[2], "traffic_weight": r[3]}
        for r in rows
    ]


def _get_winner(feature: str) -> Optional[Dict[str, Any]]:
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        SELECT variant_name, prompt_text FROM variants
        WHERE feature = ? AND status = 'winner' LIMIT 1
    """, (feature,))
    row = cursor.fetchone()
    conn.close()
    if not row:
        return None
    return {"variant_name": row[0], "prompt_text": row[1]}


def _get_by_name(feature: str, name: str) -> Optional[Dict[str, Any]]:
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        SELECT variant_name, prompt_text, status FROM variants
        WHERE feature = ? AND variant_name = ? LIMIT 1
    """, (feature, name))
    row = cursor.fetchone()
    conn.close()
    if not row:
        return None
    return {"variant_name": row[0], "prompt_text": row[1], "status": row[2]}


def use_prompt(feature: str, default_prompt: str) -> Tuple[str, str]:
    """
    Returns (prompt_text, variant_name).
    - No variants registered -> registers default as 'control' and returns it.
    - Winner exists -> returns winner.
    - Otherwise -> weighted random pick among active variants.
    """
    winner = _get_winner(feature)
    if winner:
        return winner["prompt_text"], winner["variant_name"]

    active = _list_active_variants(feature)
    if not active:
        register(feature, "control", default_prompt, traffic_weight=1.0)
        return default_prompt, "control"

    total = sum(v["traffic_weight"] for v in active) or 1.0
    pick = random.uniform(0, total)
    acc = 0.0
    for v in active:
        acc += v["traffic_weight"]
        if pick <= acc:
            return v["prompt_text"], v["variant_name"]
    v = active[-1]
    return v["prompt_text"], v["variant_name"]


def log_result(feature: str, variant_name: str, success: bool,
               duration_ms: float = 0.0, role: str = "system"):
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO variant_outcomes
            (feature, variant_name, success, duration_ms, role, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (feature, variant_name, 1 if success else 0, duration_ms, role,
              datetime.now().isoformat()))
        conn.commit()
        conn.close()
    except Exception as e:
        logger.error(f"log_result failed: {e}")


def _strip_fences(s):
    if not s:
        return ""
    s = s.strip()
    if s.startswith("```"):
        i = s.find("\n")
        if i != -1:
            s = s[i + 1:]
        if s.rstrip().endswith("```"):
            s = s.rstrip()[:-3]
    return s.strip()


def generate_variant(feature: str, base_prompt: str, hint: str = "") -> Optional[str]:
    sys = (
        "You rewrite system prompts for AI agents. "
        "Preserve the original intent, all constraints, and all instructions exactly. "
        "Only change wording, tone, or ordering. Return only the new prompt text."
    )
    user = f"""Feature: {feature}
{hint and f'Hint: {hint}'}

Original system prompt:
---
{base_prompt}
---

Write a reworded version that should produce the same behavior.
Do not add new rules. Do not remove rules. Do not use emojis. Do not use markdown."""

    try:
        r = groq_client.chat.completions.create(
            model=MODEL, max_tokens=800,
            messages=[
                {"role": "system", "content": sys},
                {"role": "user", "content": user},
            ],
        )
        text = _strip_fences(r.choices[0].message.content)
        return text if text else None
    except Exception as e:
        logger.error(f"generate_variant failed: {e}")
        return None


def start_experiment(feature: str, base_prompt: str, num_variants: int = 1) -> Dict[str, Any]:
    num_variants = max(1, min(num_variants, MAX_VARIANTS_PER_FEATURE - 1))
    register(feature, "control", base_prompt)

    created = []
    existing = _list_active_variants(feature)
    existing_names = {v["variant_name"] for v in existing}

    for i in range(1, num_variants + 1):
        name = f"variant_{chr(96 + i)}"
        if name in existing_names:
            continue
        alt = generate_variant(feature, base_prompt)
        if not alt or alt.strip() == base_prompt.strip():
            continue
        register(feature, name, alt)
        created.append(name)

    return {
        "feature": feature,
        "control": "control",
        "variants_created": created,
        "total_active": len(_list_active_variants(feature)),
    }


def _variant_stats(feature: str) -> List[Dict[str, Any]]:
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        SELECT variant_name, COUNT(*), SUM(success), AVG(duration_ms)
        FROM variant_outcomes WHERE feature = ?
        GROUP BY variant_name
    """, (feature,))
    rows = cursor.fetchall()
    conn.close()

    stats = []
    for name, total, success, avg_ms in rows:
        total = total or 0
        success = success or 0
        rate = (success / total) if total else 0.0
        stats.append({
            "variant_name": name, "total": total, "success": success,
            "success_rate": round(rate * 100, 1),
            "avg_duration_ms": round(avg_ms or 0, 0),
        })
    return stats


def evaluate(feature: str, force: bool = False) -> Dict[str, Any]:
    stats = _variant_stats(feature)
    if len(stats) < 2:
        return {"feature": feature, "decision": "insufficient_variants", "stats": stats}

    if not force:
        for s in stats:
            if s["total"] < MIN_SAMPLES_PER_VARIANT:
                return {"feature": feature, "decision": "insufficient_samples",
                        "stats": stats, "need": MIN_SAMPLES_PER_VARIANT}

    ranked = sorted(stats, key=lambda x: x["success_rate"], reverse=True)
    best = ranked[0]
    runner = ranked[1]

    if not force:
        if runner["success_rate"] <= 0:
            gap = 1.0
        else:
            gap = (best["success_rate"] - runner["success_rate"]) / runner["success_rate"]
        if gap < MIN_RELATIVE_IMPROVEMENT:
            return {"feature": feature, "decision": "no_clear_winner",
                    "gap": round(gap * 100, 1), "stats": stats}

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("UPDATE variants SET status = 'active' WHERE feature = ?", (feature,))
    cursor.execute("UPDATE variants SET status = 'winner' WHERE feature = ? AND variant_name = ?",
                   (feature, best["variant_name"]))
    cursor.execute("UPDATE variants SET status = 'loser' WHERE feature = ? AND variant_name != ?",
                   (feature, best["variant_name"]))
    conn.commit()
    conn.close()

    logger.info(f"prompt_lab: promoted {best['variant_name']} for {feature} "
                f"({best['success_rate']}% vs {runner['success_rate']}%)")

    return {
        "feature": feature, "decision": "winner_promoted",
        "winner": best["variant_name"], "winner_rate": best["success_rate"],
        "runner_up": runner["variant_name"], "runner_up_rate": runner["success_rate"],
        "stats": stats,
    }


def promote(feature: str, variant_name: str) -> bool:
    if not _get_by_name(feature, variant_name):
        return False
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("UPDATE variants SET status = 'active' WHERE feature = ?", (feature,))
    cursor.execute("UPDATE variants SET status = 'winner' WHERE feature = ? AND variant_name = ?",
                   (feature, variant_name))
    cursor.execute("UPDATE variants SET status = 'loser' WHERE feature = ? AND variant_name != ?",
                   (feature, variant_name))
    conn.commit()
    conn.close()
    return True


def reset_experiment(feature: str, keep_control: bool = True) -> bool:
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        if keep_control:
            cursor.execute("DELETE FROM variants WHERE feature = ? AND variant_name != 'control'", (feature,))
            cursor.execute("UPDATE variants SET status = 'active' WHERE feature = ?", (feature,))
        else:
            cursor.execute("DELETE FROM variants WHERE feature = ?", (feature,))
        cursor.execute("DELETE FROM variant_outcomes WHERE feature = ?", (feature,))
        conn.commit()
        conn.close()
        return True
    except Exception as e:
        logger.error(f"reset_experiment failed: {e}")
        return False


def list_experiments() -> List[Dict[str, Any]]:
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute("SELECT DISTINCT feature FROM variants ORDER BY feature")
        features = [r[0] for r in cursor.fetchall()]

        out = []
        for f in features:
            cursor.execute("""
                SELECT variant_name, prompt_text, status, traffic_weight, created_at
                FROM variants WHERE feature = ? ORDER BY variant_name
            """, (f,))
            variants = [
                {"variant_name": r[0], "prompt_text": r[1], "status": r[2],
                 "traffic_weight": r[3], "created_at": r[4]}
                for r in cursor.fetchall()
            ]
            stats = {s["variant_name"]: s for s in _variant_stats(f)}
            merged = []
            for v in variants:
                s = stats.get(v["variant_name"], {"total": 0, "success": 0,
                                                  "success_rate": 0.0, "avg_duration_ms": 0})
                merged.append({**v, **s})

            winner = next((v["variant_name"] for v in variants if v["status"] == "winner"), None)
            out.append({"feature": f, "winner": winner, "variants": merged})
        conn.close()
        return out
    except Exception as e:
        logger.error(f"list_experiments failed: {e}")
        return []


def get_feature(feature: str) -> Dict[str, Any]:
    for exp in list_experiments():
        if exp["feature"] == feature:
            return exp
    return {"feature": feature, "winner": None, "variants": []}
