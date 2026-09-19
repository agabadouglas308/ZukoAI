"""
Email and Messaging Gateway with autonomous triage.

Every inbound message is classified by Groq before any action:
  - ignore     -> newsletters, receipts, spam, automated notifications
  - escalate   -> deadlines, urgent, from important senders, needs Douglas
  - auto_draft -> routine, safely replyable, draft waits for approval

Only auto_draft messages produce an approval. Nothing sends silently.
"""
import os
import sqlite3
import imaplib
import email as email_lib
import email.header
import threading
import time
import json
import logging
import requests
from datetime import datetime
from typing import Optional, List, Dict, Any

from groq import Groq
try:
    import hitl_queue
except Exception:
    hitl_queue = None
from config import GROQ_API_KEY, GMAIL_ADDRESS, GMAIL_PASSWORD, TELEGRAM_TOKEN, TELEGRAM_CHAT_ID

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

groq_client = Groq(api_key=GROQ_API_KEY)
MODEL = "qwen/qwen3.8-27b"
DB_PATH = "gateway.db"

GMAIL_IMAP_HOST = "imap.gmail.com"
GMAIL_IMAP_PORT = 993

_watch_thread: Optional[threading.Thread] = None
_watch_stop = threading.Event()

TG_API = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}" if TELEGRAM_TOKEN else ""
_tg_last_update_id = 0
_tg_lock = threading.Lock()


def init_db():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            channel TEXT NOT NULL,
            direction TEXT NOT NULL,
            from_addr TEXT,
            to_addr TEXT,
            subject TEXT,
            body TEXT,
            external_id TEXT,
            status TEXT DEFAULT 'unread',
            triage_action TEXT,
            triage_urgency TEXT,
            triage_summary TEXT,
            triage_reason TEXT,
            triaged_at TEXT,
            created_at TEXT
        )
    """)
    cursor.execute("PRAGMA table_info(messages)")
    cols = {row[1] for row in cursor.fetchall()}
    for col, decl in [
        ("triage_action", "TEXT"),
        ("triage_urgency", "TEXT"),
        ("triage_summary", "TEXT"),
        ("triage_reason", "TEXT"),
        ("triaged_at", "TEXT"),
    ]:
        if col not in cols:
            cursor.execute(f"ALTER TABLE messages ADD COLUMN {col} {decl}")

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS approvals (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            message_id INTEGER,
            channel TEXT NOT NULL,
            to_addr TEXT NOT NULL,
            subject TEXT,
            proposed_body TEXT,
            reason TEXT,
            status TEXT DEFAULT 'pending',
            created_at TEXT,
            decided_at TEXT
        )
    """)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS watcher_state (
            key TEXT PRIMARY KEY,
            value TEXT
        )
    """)
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_msg_channel ON messages(channel)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_msg_triage ON messages(triage_action)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_appr_status ON approvals(status)")
    conn.commit()
    conn.close()


init_db()


def _now():
    return datetime.now().isoformat()


def _get_state(key: str) -> Optional[str]:
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT value FROM watcher_state WHERE key = ?", (key,))
    row = cursor.fetchone()
    conn.close()
    return row[0] if row else None


def _set_state(key: str, value: str):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO watcher_state (key, value) VALUES (?, ?)
        ON CONFLICT(key) DO UPDATE SET value = excluded.value
    """, (key, value))
    conn.commit()
    conn.close()


def store_inbound(channel: str, from_addr: str, subject: str, body: str,
                  external_id: str = "") -> int:
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO messages (channel, direction, from_addr, to_addr, subject, body, external_id, status, created_at)
        VALUES (?, 'in', ?, ?, ?, ?, ?, 'unread', ?)
    """, (channel, from_addr, GMAIL_ADDRESS if channel == "email" else TELEGRAM_CHAT_ID,
          subject, body, external_id, _now()))
    conn.commit()
    msg_id = cursor.lastrowid
    conn.close()
    return msg_id


def store_outbound(channel: str, to_addr: str, subject: str, body: str, status: str = "sent") -> int:
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO messages (channel, direction, from_addr, to_addr, subject, body, status, created_at)
        VALUES (?, 'out', ?, ?, ?, ?, ?, ?)
    """, (channel, GMAIL_ADDRESS if channel == "email" else TELEGRAM_CHAT_ID,
          to_addr, subject, body, status, _now()))
    conn.commit()
    msg_id = cursor.lastrowid
    conn.close()
    return msg_id


TRIAGE_SYS = """You triage inbound messages for Douglas, a self taught software engineering student in Uganda.

Classify each message into exactly one action:

  ignore      -> newsletters, receipts, promotional, automated notifications, spam, deliveries
  escalate    -> deadlines, lecturer or boss or family, urgent language, contracts, payments, anything requiring a decision
  auto_draft  -> routine and safely replyable: scheduling confirmations, simple questions from known contacts, quick thank-yous, acknowledgements

Return strict JSON, no other text:
{
  "action": "ignore" | "escalate" | "auto_draft",
  "urgency": "low" | "medium" | "high",
  "summary": "one short line",
  "reason": "one short sentence"
}

Rules:
- When unsure between ignore and escalate, choose escalate.
- Never choose auto_draft for anything involving money, legal, or personal identity.
- Never choose auto_draft if the sender is unknown.
"""


def triage_message(message_id: int, channel: str, from_addr: str,
                   subject: str, body: str) -> Dict[str, Any]:
    user = f"""Channel: {channel}
From: {from_addr}
Subject: {subject or '(none)'}
Body:
{body[:2000]}
"""
    try:
        r = groq_client.chat.completions.create(
            model=MODEL, max_tokens=300,
            messages=[
                {"role": "system", "content": TRIAGE_SYS},
                {"role": "user", "content": user},
            ],
        )
        raw = r.choices[0].message.content.strip()
        if raw.startswith("```"):
            raw = raw.split("\n", 1)[1].rsplit("```", 1)[0]
        parsed = json.loads(raw)
        action = parsed.get("action", "escalate")
        if action not in ("ignore", "escalate", "auto_draft"):
            action = "escalate"
        result = {
            "action": action,
            "urgency": parsed.get("urgency", "medium"),
            "summary": parsed.get("summary", ""),
            "reason": parsed.get("reason", ""),
        }
    except Exception as e:
        logger.error(f"triage failed: {e}")
        result = {"action": "escalate", "urgency": "medium",
                  "summary": "Triage failed", "reason": str(e)[:120]}

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        UPDATE messages SET triage_action = ?, triage_urgency = ?, triage_summary = ?,
                            triage_reason = ?, triaged_at = ?
        WHERE id = ?
    """, (result["action"], result["urgency"], result["summary"],
          result["reason"], _now(), message_id))
    conn.commit()
    conn.close()
    return result


def retriage(message_id: int) -> Dict[str, Any]:
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT channel, from_addr, subject, body FROM messages WHERE id = ?", (message_id,))
    row = cursor.fetchone()
    conn.close()
    if not row:
        return {"error": "Message not found."}
    channel, from_addr, subject, body = row
    return triage_message(message_id, channel, from_addr, subject, body)


def draft_reply(message_id: int, instruction: str = "") -> Dict[str, Any]:
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT channel, from_addr, subject, body FROM messages WHERE id = ?", (message_id,))
    row = cursor.fetchone()
    conn.close()
    if not row:
        return {"error": "Message not found."}
    channel, from_addr, subject, body = row

    sys = ("You write replies on behalf of Douglas. Be concise, warm, and direct. "
           "No emojis. No signatures. Match the tone of the original.")
    user = f"""Incoming message from {from_addr}
Subject: {subject or '(none)'}
Body:
{body[:2000]}

Instruction: {instruction or 'Reply naturally and briefly.'}

Only output the reply body."""

    try:
        r = groq_client.chat.completions.create(
            model=MODEL, max_tokens=600,
            messages=[{"role": "system", "content": sys},
                      {"role": "user", "content": user}],
        )
        return {"proposed_body": r.choices[0].message.content.strip()}
    except Exception as e:
        return {"error": str(e)}


def propose_reply(message_id: int, proposed_body: str, reason: str = "") -> int:
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT channel, from_addr, subject FROM messages WHERE id = ?", (message_id,))
    row = cursor.fetchone()
    if not row:
        conn.close()
        return -1
    channel, from_addr, subject = row
    cursor.execute("""
        INSERT INTO approvals (message_id, channel, to_addr, subject, proposed_body, reason, status, created_at)
        VALUES (?, ?, ?, ?, ?, ?, 'pending', ?)
    """, (message_id, channel, from_addr,
          f"Re: {subject}" if subject and not subject.startswith("Re:") else (subject or ""),
          proposed_body, reason, _now()))
    conn.commit()
    appr_id = cursor.lastrowid
    conn.close()

    # Mirror to HITL queue
    if hitl_queue is not None:
        try:
            hitl_queue.propose(
                source="gateway",
                title=f"Reply on {channel} to {from_addr}",
                description=f"approval_id={appr_id}",
                payload={"approval_id": appr_id},
                risk_level="medium",
                dedupe_key=f"gateway_approval_{appr_id}",
            )
        except Exception:
            pass

    return appr_id


def process_inbound(message_id: int) -> Dict[str, Any]:
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT channel, from_addr, subject, body FROM messages WHERE id = ?", (message_id,))
    row = cursor.fetchone()
    conn.close()
    if not row:
        return {"error": "Message not found."}
    channel, from_addr, subject, body = row

    triage = triage_message(message_id, channel, from_addr, subject, body)
    action = triage["action"]

    if action == "auto_draft":
        draft = draft_reply(message_id)
        if "proposed_body" in draft:
            appr_id = propose_reply(message_id, draft["proposed_body"],
                                    reason=f"auto: {triage['reason'][:100]}")
            return {"action": "auto_draft", "approval_id": appr_id, "triage": triage}
        return {"action": "auto_draft", "error": draft.get("error"), "triage": triage}

    return {"action": action, "triage": triage}


def list_messages(direction: Optional[str] = None, channel: Optional[str] = None,
                  triage_action: Optional[str] = None, limit: int = 50) -> List[Dict[str, Any]]:
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    q = """SELECT id, channel, direction, from_addr, to_addr, subject, body, status,
                  triage_action, triage_urgency, triage_summary, triage_reason, created_at
           FROM messages"""
    where, params = [], []
    if direction:
        where.append("direction = ?"); params.append(direction)
    if channel:
        where.append("channel = ?"); params.append(channel)
    if triage_action:
        where.append("triage_action = ?"); params.append(triage_action)
    if where:
        q += " WHERE " + " AND ".join(where)
    q += " ORDER BY id DESC LIMIT ?"; params.append(limit)
    cursor.execute(q, tuple(params))
    rows = cursor.fetchall()
    conn.close()
    return [{"id": r[0], "channel": r[1], "direction": r[2], "from_addr": r[3],
             "to_addr": r[4], "subject": r[5], "body": r[6], "status": r[7],
             "triage_action": r[8], "triage_urgency": r[9], "triage_summary": r[10],
             "triage_reason": r[11], "created_at": r[12]} for r in rows]


def list_escalated(limit: int = 50) -> List[Dict[str, Any]]:
    return list_messages(direction="in", triage_action="escalate", limit=limit)


def list_approvals(status: str = "pending", limit: int = 50) -> List[Dict[str, Any]]:
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    if status == "all":
        cursor.execute("""SELECT id, message_id, channel, to_addr, subject, proposed_body,
                                 reason, status, created_at, decided_at
                          FROM approvals ORDER BY id DESC LIMIT ?""", (limit,))
    else:
        cursor.execute("""SELECT id, message_id, channel, to_addr, subject, proposed_body,
                                 reason, status, created_at, decided_at
                          FROM approvals WHERE status = ? ORDER BY id DESC LIMIT ?""", (status, limit))
    rows = cursor.fetchall()
    conn.close()
    return [{"id": r[0], "message_id": r[1], "channel": r[2], "to_addr": r[3],
             "subject": r[4], "proposed_body": r[5], "reason": r[6],
             "status": r[7], "created_at": r[8], "decided_at": r[9]} for r in rows]


def update_approval_body(approval_id: int, new_body: str) -> bool:
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("UPDATE approvals SET proposed_body = ? WHERE id = ? AND status = 'pending'",
                   (new_body, approval_id))
    conn.commit()
    changed = cursor.rowcount
    conn.close()
    return changed > 0


def send_email(to_addr: str, subject: str, body: str) -> Dict[str, Any]:
    try:
        from email_gmail import send_email as gmail_send
        gmail_send(to_addr, subject, body)
        store_outbound("email", to_addr, subject, body, status="sent")
        return {"status": "sent", "channel": "email", "to": to_addr}
    except Exception as e:
        store_outbound("email", to_addr, subject, body, status="failed")
        return {"error": str(e)}


def send_telegram(chat_id: str, body: str) -> Dict[str, Any]:
    if not TG_API:
        return {"error": "Telegram token not configured."}
    try:
        r = requests.post(f"{TG_API}/sendMessage",
                          json={"chat_id": chat_id, "text": body[:4000]}, timeout=10)
        if r.status_code == 200:
            store_outbound("telegram", chat_id, "", body, status="sent")
            return {"status": "sent", "channel": "telegram", "to": chat_id}
        store_outbound("telegram", chat_id, "", body, status="failed")
        return {"error": f"Telegram HTTP {r.status_code}"}
    except Exception as e:
        return {"error": str(e)}


def approve(approval_id: int) -> Dict[str, Any]:
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""SELECT channel, to_addr, subject, proposed_body, status
                      FROM approvals WHERE id = ?""", (approval_id,))
    row = cursor.fetchone()
    conn.close()
    if not row:
        return {"error": "Approval not found."}
    channel, to_addr, subject, body, status = row
    if status != "pending":
        return {"error": f"Already {status}."}

    result = send_email(to_addr, subject or "(no subject)", body) if channel == "email" \
             else send_telegram(to_addr, body)

    new_status = "approved" if "error" not in result else "failed"
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("UPDATE approvals SET status = ?, decided_at = ? WHERE id = ?",
                   (new_status, _now(), approval_id))
    conn.commit()
    conn.close()
    return {**result, "approval_status": new_status}


def reject(approval_id: int) -> Dict[str, Any]:
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("UPDATE approvals SET status = 'rejected', decided_at = ? WHERE id = ? AND status = 'pending'",
                   (_now(), approval_id))
    conn.commit()
    changed = cursor.rowcount
    conn.close()
    return {"status": "rejected"} if changed else {"error": "Not found or already decided."}


def _decode_header(raw) -> str:
    if not raw:
        return ""
    parts = email_lib.header.decode_header(raw)
    out = []
    for part, enc in parts:
        if isinstance(part, bytes):
            try: out.append(part.decode(enc or "utf-8", errors="ignore"))
            except Exception: out.append(part.decode("utf-8", errors="ignore"))
        else:
            out.append(part)
    return "".join(out)


def _extract_body(msg) -> str:
    if msg.is_multipart():
        for part in msg.walk():
            ctype = part.get_content_type()
            disp = str(part.get("Content-Disposition") or "")
            if ctype == "text/plain" and "attachment" not in disp:
                try: return part.get_payload(decode=True).decode("utf-8", errors="ignore")
                except Exception: continue
        for part in msg.walk():
            if part.get_content_type() == "text/html":
                try: return part.get_payload(decode=True).decode("utf-8", errors="ignore")[:4000]
                except Exception: continue
        return ""
    try: return msg.get_payload(decode=True).decode("utf-8", errors="ignore")
    except Exception: return ""


def poll_gmail(max_emails: int = 10) -> Dict[str, Any]:
    if not GMAIL_ADDRESS or not GMAIL_PASSWORD:
        return {"error": "Gmail credentials not configured."}

    stats = {"imported": 0, "ignore": 0, "escalate": 0, "auto_draft": 0, "triaged_errors": 0}
    try:
        M = imaplib.IMAP4_SSL(GMAIL_IMAP_HOST, GMAIL_IMAP_PORT)
        M.login(GMAIL_ADDRESS, GMAIL_PASSWORD)
        M.select("INBOX")

        status, data = M.search(None, "UNSEEN")
        if status != "OK":
            M.logout()
            return {"error": "IMAP search failed."}

        ids = data[0].split()
        ids = ids[-max_emails:] if len(ids) > max_emails else ids

        for uid in ids:
            try:
                status, msg_data = M.fetch(uid, "(RFC822)")
                if status != "OK": continue
                raw = msg_data[0][1]
                msg = email_lib.message_from_bytes(raw)
                subject = _decode_header(msg.get("Subject"))
                from_addr = _decode_header(msg.get("From"))
                body = _extract_body(msg)
                external_id = f"gmail:{uid.decode()}"

                conn = sqlite3.connect(DB_PATH)
                cursor = conn.cursor()
                cursor.execute("SELECT id FROM messages WHERE external_id = ?", (external_id,))
                already = cursor.fetchone()
                conn.close()
                if already: continue

                mid = store_inbound("email", from_addr, subject, body[:8000], external_id)
                outcome = process_inbound(mid)
                action = outcome.get("action", "escalate")
                if action in stats:
                    stats[action] += 1
                stats["imported"] += 1
            except Exception as e:
                logger.warning(f"email {uid} failed: {e}")
                stats["triaged_errors"] += 1

        M.logout()
        _set_state("gmail_last_poll", _now())
        return stats
    except Exception as e:
        logger.error(f"poll_gmail failed: {e}")
        return {"error": str(e)}


def poll_telegram() -> Dict[str, Any]:
    global _tg_last_update_id
    if not TG_API:
        return {"error": "Telegram token not configured."}

    with _tg_lock:
        last = _get_state("tg_last_update_id")
        if last:
            try: _tg_last_update_id = int(last)
            except Exception: _tg_last_update_id = 0
        offset = _tg_last_update_id + 1

    stats = {"imported": 0, "ignore": 0, "escalate": 0, "auto_draft": 0}
    try:
        r = requests.get(f"{TG_API}/getUpdates",
                         params={"offset": offset, "timeout": 10}, timeout=15)
        data = r.json()
        if not data.get("ok"):
            return {"error": "getUpdates failed."}

        for upd in data["result"]:
            _tg_last_update_id = upd["update_id"]
            msg = upd.get("message") or {}
            text = msg.get("text")
            chat = msg.get("chat") or {}
            chat_id = str(chat.get("id", ""))
            sender = chat.get("username") or chat.get("first_name") or chat_id
            if not text: continue

            external_id = f"tg:{upd['update_id']}"
            conn = sqlite3.connect(DB_PATH)
            cursor = conn.cursor()
            cursor.execute("SELECT id FROM messages WHERE external_id = ?", (external_id,))
            already = cursor.fetchone()
            conn.close()
            if already: continue

            mid = store_inbound("telegram", sender, "", text, external_id)
            outcome = process_inbound(mid)
            action = outcome.get("action", "escalate")
            if action in stats: stats[action] += 1
            stats["imported"] += 1

        _set_state("tg_last_update_id", str(_tg_last_update_id))
        _set_state("tg_last_poll", _now())
        return stats
    except Exception as e:
        logger.error(f"poll_telegram failed: {e}")
        return {"error": str(e)}


def _watch_loop(interval_seconds: int):
    logger.info(f"Gateway watcher started ({interval_seconds}s)")
    while not _watch_stop.is_set():
        try:
            g = poll_gmail()
            if "error" not in g: logger.info(f"gmail: {g}")
            t = poll_telegram()
            if "error" not in t: logger.info(f"telegram: {t}")
        except Exception as e:
            logger.error(f"watcher: {e}")
        _watch_stop.wait(interval_seconds)
    logger.info("Gateway watcher stopped.")


def start_watcher(interval_seconds: int = 180):
    global _watch_thread
    if _watch_thread and _watch_thread.is_alive():
        return {"status": "already_running"}
    _watch_stop.clear()
    _watch_thread = threading.Thread(target=_watch_loop, args=(interval_seconds,), daemon=True)
    _watch_thread.start()
    return {"status": "started", "interval_seconds": interval_seconds}


def stop_watcher():
    _watch_stop.set()
    if _watch_thread: _watch_thread.join(timeout=3)
    return {"status": "stopped"}


def watcher_status() -> Dict[str, Any]:
    return {
        "running": _watch_thread is not None and _watch_thread.is_alive(),
        "last_gmail_poll": _get_state("gmail_last_poll"),
        "last_tg_poll": _get_state("last_tg_poll") or _get_state("tg_last_poll"),
    }
