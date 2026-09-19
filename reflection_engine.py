import sqlite3
import threading
import logging
import json
from datetime import datetime
from groq import Groq
from config import GROQ_API_KEY

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

groq_client = Groq(api_key=GROQ_API_KEY)
DB_PATH = "reflection.db"

MAX_REFLECTIONS_PER_FEATURE = 50
LESSONS_INJECTED = 3


# ── Database ────────────────────────────────────
def init_db():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS reflections (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            feature TEXT NOT NULL,
            input_summary TEXT,
            output_summary TEXT,
            score INTEGER,
            critique TEXT,
            lesson TEXT,
            created_at TEXT
        )
    """)
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_feature ON reflections(feature)")
    conn.commit()
    conn.close()


init_db()


# ── Lesson retrieval (used by features before generating) ──
def get_lessons(feature, limit=LESSONS_INJECTED):
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute("""
            SELECT lesson FROM reflections
            WHERE feature = ? AND lesson IS NOT NULL AND lesson != ''
            ORDER BY id DESC LIMIT ?
        """, (feature, limit))
        rows = cursor.fetchall()
        conn.close()
        return [r[0] for r in rows if r[0]]
    except Exception as e:
        logger.error(f"get_lessons failed: {e}")
        return []


def build_reflection_context(feature, limit=LESSONS_INJECTED):
    """
    Produce a prompt fragment that features splice into their LLM call.
    Returns empty string if there are no lessons yet.
    """
    lessons = get_lessons(feature, limit)
    if not lessons:
        return ""
    lines = [
        "Lessons from your own past performance on this exact task:",
        "Apply these if relevant. Do not mention them to the user.",
    ]
    for l in lessons:
        lines.append(f"- {l}")
    return "\n".join(lines)


# ── Critique generation (background) ────────────
def generate_critique(feature, input_text, output_text):
    prompt = f"""You are Zuko reviewing your own past output.

Feature: {feature}
Input the user gave: {input_text[:1200]}
Output you produced: {output_text[:2000]}

Answer honestly in this exact JSON shape:
{{
  "score": <1 to 10, quality score>,
  "critique": "<1 to 3 sentences about what could be better>",
  "lesson": "<one specific, actionable instruction for next time, written to your future self, under 25 words>"
}}

Rules:
- Be honest. Do not be kind.
- The lesson must be specific and testable.
- Only produce JSON, no other text."""

    try:
        response = groq_client.chat.completions.create(
            model="qwen/qwen3.8-27b",
            max_tokens=400,
            messages=[{"role": "user", "content": prompt}]
        )
        content = response.choices[0].message.content.strip()
        if content.startswith("```"):
            content = content.split("\n", 1)[1].rsplit("```", 1)[0]
        return json.loads(content)
    except Exception as e:
        logger.error(f"generate_critique failed: {e}")
        return None


def _prune_feature(feature):
    """Keep only the newest MAX_REFLECTIONS_PER_FEATURE rows for a feature."""
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute("""
            DELETE FROM reflections
            WHERE feature = ?
            AND id NOT IN (
                SELECT id FROM reflections
                WHERE feature = ?
                ORDER BY id DESC LIMIT ?
            )
        """, (feature, feature, MAX_REFLECTIONS_PER_FEATURE))
        conn.commit()
        conn.close()
    except Exception as e:
        logger.error(f"prune failed: {e}")


def save_reflection(feature, input_text, output_text, parsed):
    if not parsed:
        return
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO reflections
            (feature, input_summary, output_summary, score, critique, lesson, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            feature,
            input_text[:2000] if input_text else "",
            output_text[:2000] if output_text else "",
            int(parsed.get("score", 0) or 0),
            parsed.get("critique", ""),
            parsed.get("lesson", ""),
            datetime.now().isoformat(),
        ))
        conn.commit()
        conn.close()
        _prune_feature(feature)
    except Exception as e:
        logger.error(f"save_reflection failed: {e}")


def _reflect_worker(feature, input_text, output_text):
    try:
        parsed = generate_critique(feature, input_text, output_text)
        if parsed:
            save_reflection(feature, input_text, output_text, parsed)
            logger.info(f"Reflected on {feature}: score={parsed.get('score')} lesson='{parsed.get('lesson','')[:80]}'")
    except Exception as e:
        logger.error(f"Reflection worker failed for {feature}: {e}")


def reflect_async(feature, input_text, output_text):
    """Kick off a background critique. Returns immediately."""
    if not output_text or not str(output_text).strip():
        return
    t = threading.Thread(
        target=_reflect_worker,
        args=(feature, input_text, output_text),
        daemon=True,
    )
    t.start()


# ── Viewer helpers ─────────────────────────────
def list_reflections(feature=None, limit=100):
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        if feature:
            cursor.execute("""
                SELECT id, feature, score, critique, lesson, created_at
                FROM reflections WHERE feature = ?
                ORDER BY id DESC LIMIT ?
            """, (feature, limit))
        else:
            cursor.execute("""
                SELECT id, feature, score, critique, lesson, created_at
                FROM reflections
                ORDER BY id DESC LIMIT ?
            """, (limit,))
        rows = cursor.fetchall()
        conn.close()
        return [
            {"id": r[0], "feature": r[1], "score": r[2],
             "critique": r[3], "lesson": r[4], "created_at": r[5]}
            for r in rows
        ]
    except Exception as e:
        logger.error(f"list_reflections failed: {e}")
        return []


def list_features():
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute("SELECT DISTINCT feature FROM reflections ORDER BY feature")
        rows = cursor.fetchall()
        conn.close()
        return [r[0] for r in rows]
    except Exception:
        return []


def clear_reflections(feature=None):
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        if feature:
            cursor.execute("DELETE FROM reflections WHERE feature = ?", (feature,))
        else:
            cursor.execute("DELETE FROM reflections")
        conn.commit()
        conn.close()
        return True
    except Exception as e:
        logger.error(f"clear_reflections failed: {e}")
        return False
