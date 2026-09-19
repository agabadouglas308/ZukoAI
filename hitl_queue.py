"""
Human-in-the-Loop Queue.

Single unified approval inbox. Any module can propose an action via
`propose(...)`. Nothing executes until you call `approve(id)`.
"""
import sqlite3
import json
import logging
import threading
from datetime import datetime
from typing import Optional, List, Dict, Any, Callable

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

DB_PATH = "hitl.db"
_lock = threading.RLock()

# Callbacks registered per source. When a proposal is approved, the
# matching callback runs with the payload.
_executors: Dict[str, Callable[[Dict[str, Any]], Dict[str, Any]]] = {}


def init_db():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS queue (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            source TEXT NOT NULL,
            title TEXT NOT NULL,
            description TEXT,
            payload TEXT,
            risk_level TEXT DEFAULT 'medium',
            status TEXT DEFAULT 'pending',
            result TEXT,
            created_at TEXT,
            decided_at TEXT,
            decided_by TEXT
        )
    """)
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_queue_status ON queue(status)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_queue_source ON queue(source)")
    conn.commit()
    conn.close()


init_db()


def _now() -> str:
    return datetime.now().isoformat()


def register_executor(source: str, fn: Callable[[Dict[str, Any]], Dict[str, Any]]):
    """Register the function that runs when a proposal from this source is approved."""
    _executors[source] = fn
    logger.info(f"HITL: registered executor for source '{source}'")


def propose(source: str, title: str, description: str = "",
            payload: Optional[Dict[str, Any]] = None,
            risk_level: str = "medium",
            dedupe_key: Optional[str] = None) -> Dict[str, Any]:
    """
    Add a proposal to the queue. Returns the created row.
    If `dedupe_key` is provided and an identical pending entry exists, it is
    skipped and the existing entry is returned.
    """
    with _lock:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()

        if dedupe_key:
            cursor.execute("""
                SELECT id FROM queue
                WHERE status = 'pending' AND source = ? AND description = ?
            """, (source, dedupe_key))
            existing = cursor.fetchone()
            if existing:
                conn.close()
                return {"status": "duplicate", "id": existing[0]}

        cursor.execute("""
            INSERT INTO queue (source, title, description, payload, risk_level, status, created_at)
            VALUES (?, ?, ?, ?, ?, 'pending', ?)
        """, (source, title, description,
              json.dumps(payload or {}), risk_level, _now()))
        conn.commit()
        row_id = cursor.lastrowid
        conn.close()

        logger.info(f"HITL: queued #{row_id} from {source}: {title[:60]}")
        return {"status": "queued", "id": row_id}


def list_pending(source: Optional[str] = None, limit: int = 100) -> List[Dict[str, Any]]:
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    if source:
        cursor.execute("""
            SELECT id, source, title, description, payload, risk_level, status, result, created_at, decided_at
            FROM queue WHERE status = 'pending' AND source = ? ORDER BY id DESC LIMIT ?
        """, (source, limit))
    else:
        cursor.execute("""
            SELECT id, source, title, description, payload, risk_level, status, result, created_at, decided_at
            FROM queue WHERE status = 'pending' ORDER BY id DESC LIMIT ?
        """, (limit,))
    rows = cursor.fetchall()
    conn.close()
    return [_row_to_dict(r) for r in rows]


def list_history(limit: int = 100) -> List[Dict[str, Any]]:
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        SELECT id, source, title, description, payload, risk_level, status, result, created_at, decided_at
        FROM queue WHERE status != 'pending' ORDER BY id DESC LIMIT ?
    """, (limit,))
    rows = cursor.fetchall()
    conn.close()
    return [_row_to_dict(r) for r in rows]


def _row_to_dict(r) -> Dict[str, Any]:
    try:
        payload = json.loads(r[4]) if r[4] else {}
    except Exception:
        payload = {}
    return {
        "id": r[0], "source": r[1], "title": r[2], "description": r[3],
        "payload": payload, "risk_level": r[5], "status": r[6],
        "result": r[7], "created_at": r[8], "decided_at": r[9],
    }


def get(proposal_id: int) -> Optional[Dict[str, Any]]:
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        SELECT id, source, title, description, payload, risk_level, status, result, created_at, decided_at
        FROM queue WHERE id = ?
    """, (proposal_id,))
    row = cursor.fetchone()
    conn.close()
    return _row_to_dict(row) if row else None


def update_payload(proposal_id: int, payload: Dict[str, Any]) -> bool:
    with _lock:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute("""
            UPDATE queue SET payload = ?
            WHERE id = ? AND status = 'pending'
        """, (json.dumps(payload), proposal_id))
        conn.commit()
        changed = cursor.rowcount
        conn.close()
        return changed > 0


def approve(proposal_id: int, decided_by: str = "user") -> Dict[str, Any]:
    """Run the registered executor for this proposal's source with its payload."""
    proposal = get(proposal_id)
    if not proposal:
        return {"error": "Proposal not found."}
    if proposal["status"] != "pending":
        return {"error": f"Already {proposal['status']}."}

    source = proposal["source"]
    executor = _executors.get(source)
    if not executor:
        result = {"error": f"No executor registered for source '{source}'."}
    else:
        try:
            result = executor(proposal["payload"])
        except Exception as e:
            logger.error(f"HITL executor for {source} failed: {e}", exc_info=True)
            result = {"error": str(e)}

    ok = "error" not in result
    new_status = "approved" if ok else "failed"

    with _lock:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute("""
            UPDATE queue SET status = ?, result = ?, decided_at = ?, decided_by = ?
            WHERE id = ?
        """, (new_status, json.dumps(result), _now(), decided_by, proposal_id))
        conn.commit()
        conn.close()

    # Log outcome
    try:
        import outcome_tracker
        outcome_tracker.record(
            feature=f"hitl/{source}",
            outcome="success" if ok else "failure",
            duration_ms=0.0,
            role=decided_by,
            input_summary=proposal["title"][:200],
        )
    except Exception:
        pass

    return {"status": new_status, "id": proposal_id, "result": result}


def reject(proposal_id: int, decided_by: str = "user") -> Dict[str, Any]:
    with _lock:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute("""
            UPDATE queue SET status = 'rejected', decided_at = ?, decided_by = ?
            WHERE id = ? AND status = 'pending'
        """, (_now(), decided_by, proposal_id))
        conn.commit()
        changed = cursor.rowcount
        conn.close()
    return {"status": "rejected"} if changed else {"error": "Not found or already decided."}


def stats() -> Dict[str, Any]:
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM queue WHERE status = 'pending'")
    pending = cursor.fetchone()[0]
    cursor.execute("SELECT COUNT(*) FROM queue WHERE status = 'approved'")
    approved = cursor.fetchone()[0]
    cursor.execute("SELECT COUNT(*) FROM queue WHERE status = 'rejected'")
    rejected = cursor.fetchone()[0]
    cursor.execute("SELECT COUNT(*) FROM queue WHERE status = 'failed'")
    failed = cursor.fetchone()[0]
    conn.close()
    return {"pending": pending, "approved": approved,
            "rejected": rejected, "failed": failed,
            "total": pending + approved + rejected + failed}


def clear_history():
    with _lock:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute("DELETE FROM queue WHERE status != 'pending'")
        conn.commit()
        conn.close()
    return {"status": "cleared"}
