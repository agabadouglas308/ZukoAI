"""Prompt Optimizer: rewrites rough prompts into clear, specific ones."""
import sqlite3
import logging
import json
import time
from datetime import datetime
from groq import Groq
from config import GROQ_API_KEY

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

groq_client = Groq(api_key=GROQ_API_KEY)
MODEL = "qwen/qwen3.8-27b"
DB_PATH = "prompt_optimizer.db"


def init_db():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS optimizations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            mode TEXT,
            original_prompt TEXT,
            optimized_prompt TEXT,
            reasoning TEXT,
            target_feature TEXT,
            created_at TEXT
        )
    """)
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_mode ON optimizations(mode)")
    conn.commit()
    conn.close()


init_db()

VALID_MODES = {"clarify", "expand", "constrain", "formalize"}

MODE_INSTRUCTIONS = {
    "clarify":   "Resolve ambiguity. Replace vague words with concrete ones. Add missing constraints (length, tone, audience, format) if implied.",
    "expand":    "Enrich with structure and detail. Add a role, output format, and 1 or 2 examples. Keep under 150 words.",
    "constrain": "Cut noise. Remove redundant phrases, softeners, filler words. Keep every instruction that materially changes the output.",
    "formalize": "Convert casual phrasing to professional instructional language. Imperative voice, precise nouns, neutral tone.",
}


def _reflection_context():
    try:
        import reflection_engine
        return reflection_engine.build_reflection_context("prompt_optimizer")
    except Exception:
        return ""


def _reflect(input_summary, output_summary):
    try:
        import reflection_engine
        reflection_engine.reflect_async(
            feature="prompt_optimizer",
            input_text=input_summary,
            output_text=output_summary,
        )
    except Exception:
        pass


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


def optimize(prompt, mode="clarify", target_feature="", context=""):
    if not prompt or not prompt.strip():
        return {"error": "Prompt is empty."}
    if mode not in VALID_MODES:
        mode = "clarify"

    sys_parts = [
        "You are the Zuko Prompt Optimizer. You take a rough prompt and rewrite it.",
        "Rules:",
        "- Preserve the original intent exactly.",
        "- Never invent facts or change what the user is asking for.",
        "- Never add emojis.",
        "- Never wrap the output in quotes.",
        'Respond in strict JSON: {"optimized": "...", "reasoning": "..."}',
    ]

    ctx = _reflection_context()
    if ctx:
        sys_parts.append(ctx)

    user_parts = [
        f"Mode: {mode}",
        f"Instruction: {MODE_INSTRUCTIONS[mode]}",
    ]
    if target_feature:
        user_parts.append(f"Target feature: {target_feature}")
    if context:
        user_parts.append(f"Extra context: {context}")
    user_parts.append("")
    user_parts.append("Original prompt:")
    user_parts.append(prompt.strip())
    user_parts.append("")
    user_parts.append("Return only JSON.")

    try:
        t0 = time.time()
        r = groq_client.chat.completions.create(
            model=MODEL,
            max_tokens=800,
            messages=[
                {"role": "system", "content": "\n".join(sys_parts)},
                {"role": "user", "content": "\n".join(user_parts)},
            ],
        )
        raw = _strip_fences(r.choices[0].message.content)
        parsed = json.loads(raw)
        optimized = parsed.get("optimized", "").strip()
        reasoning = parsed.get("reasoning", "").strip()

        if not optimized:
            return {"error": "Optimizer returned an empty result."}

        duration_ms = (time.time() - t0) * 1000

        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO optimizations
            (mode, original_prompt, optimized_prompt, reasoning, target_feature, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (mode, prompt, optimized, reasoning, target_feature,
              datetime.now().isoformat()))
        conn.commit()
        conn.close()

        try:
            import outcome_tracker
            outcome_tracker.record_from_result(
                feature=f"prompt_optimizer/{mode}",
                result=optimized,
                duration_ms=duration_ms,
                role="system",
                input_summary=prompt[:200],
            )
        except Exception:
            pass

        _reflect(
            input_summary=f"mode={mode} original={prompt[:300]}",
            output_summary=f"optimized={optimized[:500]}",
        )

        return {
            "original": prompt,
            "optimized": optimized,
            "reasoning": reasoning,
            "mode": mode,
            "target_feature": target_feature,
        }

    except json.JSONDecodeError as e:
        return {"error": f"Optimizer returned invalid JSON: {e}"}
    except Exception as e:
        logger.error(f"optimize failed: {e}", exc_info=True)
        return {"error": str(e)}


def optimize_multiple(prompt, modes=None, target_feature=""):
    if modes is None:
        modes = ["clarify", "expand", "constrain", "formalize"]
    results = {}
    for m in modes:
        if m not in VALID_MODES:
            continue
        results[m] = optimize(prompt, mode=m, target_feature=target_feature)
    return results


def history(limit=50, mode=None):
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        if mode:
            cursor.execute("""
                SELECT id, mode, original_prompt, optimized_prompt, reasoning,
                       target_feature, created_at
                FROM optimizations WHERE mode = ?
                ORDER BY id DESC LIMIT ?
            """, (mode, limit))
        else:
            cursor.execute("""
                SELECT id, mode, original_prompt, optimized_prompt, reasoning,
                       target_feature, created_at
                FROM optimizations
                ORDER BY id DESC LIMIT ?
            """, (limit,))
        rows = cursor.fetchall()
        conn.close()
        return [
            {"id": r[0], "mode": r[1], "original": r[2], "optimized": r[3],
             "reasoning": r[4], "target_feature": r[5], "created_at": r[6]}
            for r in rows
        ]
    except Exception as e:
        logger.error(f"history failed: {e}")
        return []


def clear(feature_id=None):
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        if feature_id:
            cursor.execute("DELETE FROM optimizations WHERE id = ?", (feature_id,))
        else:
            cursor.execute("DELETE FROM optimizations")
        conn.commit()
        conn.close()
        return True
    except Exception as e:
        logger.error(f"clear failed: {e}")
        return False
