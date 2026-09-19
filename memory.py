import sqlite3
import os
from datetime import datetime
from typing import List, Tuple
import vector_memory
import logging
import threading
import time

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

ROLE_DB = {
    "owner": "owner_memory.db",
    "admin": "admin_memory.db",
    "member": "member_memory.db",
    "user": "user_memory.db",
}

SHORT_TERM_LIMIT = 20
AUTO_PROMOTE_INTERVAL = 300


def _get_db_path(role: str) -> str:
    return ROLE_DB.get(role, "member_memory.db")


def _get_connection(role: str):
    return sqlite3.connect(_get_db_path(role))


def _init_db(role: str):
    conn = _get_connection(role)
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS chat_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            role TEXT,
            message TEXT,
            feature TEXT,
            timestamp TEXT
        )
    """)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS facts (
            id INTEGER PRIMARY KEY,
            fact TEXT,
            category TEXT,
            timestamp TEXT
        )
    """)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS sessions (
            id INTEGER PRIMARY KEY,
            session_name TEXT,
            created_at TEXT
        )
    """)
    conn.commit()
    conn.close()


for role in ROLE_DB.keys():
    _init_db(role)


def get_recent_memory(role: str = "member", limit: int = SHORT_TERM_LIMIT) -> List[Tuple]:
    conn = _get_connection(role)
    cursor = conn.cursor()
    cursor.execute("""
        SELECT id, role, message, timestamp FROM chat_history
        ORDER BY timestamp DESC LIMIT ?
    """, (limit,))
    rows = cursor.fetchall()
    conn.close()
    return rows


def save_message(role: str, message_role: str, message: str, feature: str = "general"):
    conn = _get_connection(role)
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO chat_history (role, message, feature, timestamp)
        VALUES (?, ?, ?, ?)
    """, (message_role, message, feature, datetime.now().strftime("%Y-%m-%d %H:%M:%S")))
    cursor.execute("""
        DELETE FROM chat_history WHERE id NOT IN (
            SELECT id FROM chat_history ORDER BY timestamp DESC LIMIT ?
        )
    """, (SHORT_TERM_LIMIT,))
    conn.commit()
    conn.close()


def save_fact(role: str, fact: str, category: str = "general", collection_type: str = "personal"):
    vector_memory.add_to_long_term(fact, role, category, collection_type)


def get_facts(role: str = "member", limit: int = 10, collection_type: str = "personal"):
    entries = vector_memory.get_all_long_term(role, limit, collection_type)
    return [(e["text"], e["metadata"].get("category", "general"), e["metadata"].get("timestamp", "")) for e in entries]


def search_facts(role: str, query: str, top_k: int = 5, collection_type: str = "personal"):
    return vector_memory.search_long_term(query, role, top_k, collection_type)


def get_memory_summary(role: str = "member") -> dict:
    conn = _get_connection(role)
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM chat_history")
    messages = cursor.fetchone()[0]
    cursor.execute("SELECT COUNT(*) FROM facts")
    facts = cursor.fetchone()[0]
    cursor.execute("SELECT COUNT(*) FROM sessions")
    sessions = cursor.fetchone()[0]
    conn.close()
    vector_count = vector_memory.count_long_term(role, "personal")
    team_count = vector_memory.count_long_term("team")
    classified_count = vector_memory.count_long_term(role, "classified")
    return {
        "messages": messages,
        "facts": facts,
        "sessions": sessions,
        "vector_facts": vector_count,
        "team_facts": team_count,
        "classified_facts": classified_count
    }


def clear_all_memory(role: str = "member"):
    conn = _get_connection(role)
    cursor = conn.cursor()
    cursor.execute("DELETE FROM chat_history")
    cursor.execute("DELETE FROM facts")
    cursor.execute("DELETE FROM sessions")
    conn.commit()
    conn.close()
    vector_memory.delete_all_for_role(role, "personal")
    vector_memory.delete_all_for_role(role, "classified")


def ask_ai_with_memory(prompt: str, role: str = "member"):
    from groq import Groq
    from config import GROQ_API_KEY
    client = Groq(api_key=GROQ_API_KEY)
    relevant_personal = vector_memory.search_long_term(prompt, role, top_k=3, collection_type="personal")
    relevant_team = vector_memory.search_long_term(prompt, role, top_k=3, collection_type="team")
    context = ""
    if relevant_personal:
        context += "Personal context:\n" + "\n".join([f"- {r['text']}" for r in relevant_personal]) + "\n"
    if relevant_team:
        context += "Team context:\n" + "\n".join([f"- {r['text']}" for r in relevant_team]) + "\n"
    if not context:
        context = "No prior context."
    response = client.chat.completions.create(
        model="qwen/qwen3.8-27b",
        max_tokens=600,
        messages=[
            {"role": "system", "content": "You are Zuko. Use the provided context to personalize your answer."},
            {"role": "user", "content": f"Context:\n{context}\n\nQuestion: {prompt}"}
        ]
    )
    return response.choices[0].message.content, context


_auto_promote_running = False
_auto_promote_thread = None


def _should_promote(text: str) -> bool:
    if len(text) > 100:
        return True
    keywords = ["remember", "important", "always", "never", "project", "mission", "goal", "preference"]
    return any(kw in text.lower() for kw in keywords)


def _auto_promote_worker():
    global _auto_promote_running
    while _auto_promote_running:
        try:
            for role in ROLE_DB.keys():
                conn = _get_connection(role)
                cursor = conn.cursor()
                cursor.execute("SELECT id, message FROM chat_history ORDER BY timestamp DESC LIMIT 5")
                rows = cursor.fetchall()
                conn.close()
                for msg_id, msg in rows:
                    if _should_promote(msg):
                        existing = vector_memory.search_long_term(msg, role, top_k=1)
                        if not existing or existing[0]["metadata"].get("text") != msg:
                            vector_memory.add_to_long_term(msg, role, "auto_promoted", "personal")
                            logger.info(f"Auto-promoted message {msg_id} for role {role}")
        except Exception as e:
            logger.error(f"Auto-promote error: {e}")
        time.sleep(AUTO_PROMOTE_INTERVAL)


def start_auto_promote():
    global _auto_promote_running, _auto_promote_thread
    if _auto_promote_running:
        return
    _auto_promote_running = True
    _auto_promote_thread = threading.Thread(target=_auto_promote_worker, daemon=True)
    _auto_promote_thread.start()


def stop_auto_promote():
    global _auto_promote_running
    _auto_promote_running = False