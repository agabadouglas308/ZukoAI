"""
File System Watcher.

Polls registered folders, detects new files, reads them, proposes an
action, and waits for approval before running it. Nothing is executed
automatically — every file becomes a proposal in the approval queue.
"""
import os
import sqlite3
import threading
import time
import logging
from datetime import datetime
from typing import Optional, List, Dict, Any

try:
    import hitl_queue
except Exception:
    hitl_queue = None

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

DB_PATH = "file_watcher.db"

DEFAULT_POLL_INTERVAL = 30  # seconds
MAX_SCAN_FILES = 500
MAX_SCAN_DEPTH = 4
SKIP_DIRS = {'venv', '.venv', 'node_modules', '.git', '__pycache__',
             'chroma_db', 'dist', 'build', '.next', '.cache', 'site-packages',
             '.local', '.npm', '.cargo', 'target'}

_watch_thread: Optional[threading.Thread] = None
_watch_stop = threading.Event()

TEXT_EXT = {".txt", ".md", ".csv", ".json", ".log", ".xml", ".yaml", ".yml", ".rst"}
CODE_EXT = {".py", ".js", ".ts", ".jsx", ".tsx", ".java", ".c", ".cpp", ".h", ".hpp",
            ".cs", ".go", ".rs", ".rb", ".php", ".swift", ".kt", ".html", ".css", ".scss"}
DOC_EXT = {".pdf", ".docx", ".doc"}
IMAGE_EXT = {".png", ".jpg", ".jpeg", ".gif", ".bmp", ".webp"}


def init_db():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS folders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            path TEXT UNIQUE NOT NULL,
            enabled INTEGER DEFAULT 1,
            added_at TEXT
        )
    """)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS files (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            folder_id INTEGER,
            path TEXT UNIQUE NOT NULL,
            filename TEXT,
            extension TEXT,
            size_bytes INTEGER,
            detected_at TEXT,
            processed_at TEXT,
            status TEXT DEFAULT 'detected'
        )
    """)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS proposals (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            file_id INTEGER,
            action TEXT NOT NULL,
            reason TEXT,
            preview TEXT,
            result TEXT,
            status TEXT DEFAULT 'pending',
            created_at TEXT,
            decided_at TEXT
        )
    """)
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_files_folder ON files(folder_id)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_prop_status ON proposals(status)")
    conn.commit()
    conn.close()


init_db()


def _now():
    return datetime.now().isoformat()


# ── Folder management ──────────────────────────
def register_folder(path: str) -> Dict[str, Any]:
    path = os.path.abspath(os.path.expanduser(path))
    if not os.path.isdir(path):
        try:
            os.makedirs(path, exist_ok=True)
        except Exception as e:
            return {"error": f"Could not create folder: {e}"}
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute("""
            INSERT OR IGNORE INTO folders (path, enabled, added_at)
            VALUES (?, 1, ?)
        """, (path, _now()))
        conn.commit()
        conn.close()
        return {"status": "ok", "path": path}
    except Exception as e:
        return {"error": str(e)}


def unregister_folder(folder_id: int) -> Dict[str, Any]:
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute("DELETE FROM folders WHERE id = ?", (folder_id,))
        conn.commit()
        conn.close()
        return {"status": "ok"}
    except Exception as e:
        return {"error": str(e)}


def list_folders() -> List[Dict[str, Any]]:
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT id, path, enabled, added_at FROM folders ORDER BY id DESC")
    rows = cursor.fetchall()
    conn.close()
    return [{"id": r[0], "path": r[1], "enabled": bool(r[2]), "added_at": r[3]} for r in rows]


# ── Detection ──────────────────────────────────
def _classify_extension(path: str) -> str:
    ext = os.path.splitext(path)[1].lower()
    if ext in TEXT_EXT: return "text"
    if ext in CODE_EXT: return "code"
    if ext in DOC_EXT: return "document"
    if ext in IMAGE_EXT: return "image"
    return "other"


def _suggest_action(path: str, filename: str) -> Dict[str, Any]:
    """Suggest an action based on filename and extension."""
    name = filename.lower()
    ext = os.path.splitext(filename)[1].lower()
    kind = _classify_extension(path)

    if "cv" in name or "resume" in name:
        return {"action": "jobs_analyse", "reason": "filename suggests a CV or resume"}
    if "job" in name and ("desc" in name or "posting" in name or "offer" in name):
        return {"action": "jobs_analyse", "reason": "filename suggests a job description"}

    if kind == "code":
        return {"action": "code_review", "reason": "code file"}
    if kind == "document":
        return {"action": "summarise", "reason": "document file"}
    if kind == "image":
        return {"action": "describe_image", "reason": "image file"}
    if kind == "text":
        return {"action": "summarise", "reason": "text file"}
    return {"action": "unknown", "reason": "unrecognised file type"}


def scan_folders() -> Dict[str, Any]:
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT id, path FROM folders WHERE enabled = 1")
    folders = cursor.fetchall()

    detected: List[Dict[str, Any]] = []
    truncated = False
    scanned = 0

    for folder_id, folder_path in folders:
        if not os.path.isdir(folder_path):
            continue

        root_depth = folder_path.rstrip(os.sep).count(os.sep)

        for root, dirs, files in os.walk(folder_path):
            # Prune heavy dirs and enforce depth
            depth = root.rstrip(os.sep).count(os.sep) - root_depth
            dirs[:] = [
                d for d in dirs
                if not d.startswith(".")
                and d not in SKIP_DIRS
                and depth < MAX_SCAN_DEPTH
            ]

            for fname in files:
                if fname.startswith("."):
                    continue
                if scanned >= MAX_SCAN_FILES:
                    truncated = True
                    break

                full = os.path.join(root, fname)
                cursor.execute("SELECT id FROM files WHERE path = ?", (full,))
                if cursor.fetchone():
                    scanned += 1
                    continue

                try:
                    size = os.path.getsize(full)
                except Exception:
                    size = 0
                ext = os.path.splitext(fname)[1].lower()
                cursor.execute("""
                    INSERT INTO files (folder_id, path, filename, extension, size_bytes, detected_at, status)
                    VALUES (?, ?, ?, ?, ?, ?, 'detected')
                """, (folder_id, full, fname, ext, size, _now()))
                detected.append({"path": full, "filename": fname})
                scanned += 1

            if truncated:
                break
        if truncated:
            break

    conn.commit()
    conn.close()
    return {
        "new_files": len(detected),
        "files": detected[:50],
        "truncated": truncated,
        "scanned": scanned,
        "max_files": MAX_SCAN_FILES,
    }


# ── Proposal creation ──────────────────────────
def _read_text_file(path: str, limit: int = 6000) -> str:
    try:
        with open(path, "r", encoding="utf-8", errors="ignore") as f:
            return f.read()[:limit]
    except Exception as e:
        return f"[read failed: {e}]"


def _read_pdf(path: str, limit: int = 6000) -> str:
    try:
        try:
            from pypdf import PdfReader
        except ImportError:
            from PyPDF2 import PdfReader
        reader = PdfReader(path)
        out = []
        for page in reader.pages[:20]:
            t = page.extract_text() or ""
            if t.strip():
                out.append(t)
            if sum(len(x) for x in out) > limit:
                break
        return "\n\n".join(out)[:limit]
    except Exception as e:
        return f"[pdf read failed: {e}]"


def _read_docx(path: str, limit: int = 6000) -> str:
    try:
        from docx import Document
        doc = Document(path)
        text = "\n".join(p.text for p in doc.paragraphs if p.text.strip())
        return text[:limit]
    except Exception as e:
        return f"[docx read failed: {e}]"


def _read_image_bytes(path: str) -> bytes:
    try:
        with open(path, "rb") as f:
            return f.read()
    except Exception:
        return b""


def build_proposal(file_id: int, force_action: str = "") -> Dict[str, Any]:
    """Read the file, suggest an action, create a proposal."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT path, filename FROM files WHERE id = ?", (file_id,))
    row = cursor.fetchone()
    conn.close()
    if not row:
        return {"error": "File not found."}
    path, filename = row

    if not os.path.exists(path):
        return {"error": "File no longer exists on disk."}

    suggested = _suggest_action(path, filename)
    action = force_action or suggested["action"]
    reason = suggested["reason"]

    preview = ""
    kind = _classify_extension(path)
    if kind == "text" or kind == "code":
        preview = _read_text_file(path, 2000)
    elif os.path.splitext(filename)[1].lower() == ".pdf":
        preview = _read_pdf(path, 2000)
    elif os.path.splitext(filename)[1].lower() in (".docx", ".doc"):
        preview = _read_docx(path, 2000)
    elif kind == "image":
        preview = f"[image file, {os.path.getsize(path)} bytes]"
    else:
        preview = f"[{kind} file, {os.path.getsize(path)} bytes]"

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO proposals (file_id, action, reason, preview, status, created_at)
        VALUES (?, ?, ?, ?, 'pending', ?)
    """, (file_id, action, reason, preview, _now()))
    cursor.execute("UPDATE files SET status = 'proposed', processed_at = ? WHERE id = ?",
                   (_now(), file_id))
    conn.commit()
    prop_id = cursor.lastrowid
    conn.close()

    if hitl_queue is not None:
        try:
            hitl_queue.propose(
                source="file_watcher",
                title=f"{action}: {filename}",
                description=f"proposal_id={prop_id}",
                payload={"proposal_id": prop_id},
                risk_level="low",
                dedupe_key=f"file_watcher_{prop_id}",
            )
        except Exception:
            pass

    return {"status": "ok", "proposal_id": prop_id, "action": action,
            "reason": reason, "preview": preview}


# ── Action execution ───────────────────────────
def execute_proposal(proposal_id: int) -> Dict[str, Any]:
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        SELECT p.file_id, p.action, p.status, f.path, f.filename
        FROM proposals p JOIN files f ON f.id = p.file_id
        WHERE p.id = ?
    """, (proposal_id,))
    row = cursor.fetchone()
    conn.close()
    if not row:
        return {"error": "Proposal not found."}
    file_id, action, status, path, filename = row
    if status != "pending":
        return {"error": f"Already {status}."}
    if not os.path.exists(path):
        return {"error": "File no longer exists on disk."}

    result = ""
    try:
        if action == "summarise":
            text = ""
            ext = os.path.splitext(filename)[1].lower()
            if ext == ".pdf":
                text = _read_pdf(path, 8000)
            elif ext in (".docx", ".doc"):
                text = _read_docx(path, 8000)
            else:
                text = _read_text_file(path, 8000)
            from groq import Groq
            from config import GROQ_API_KEY
            client = Groq(api_key=GROQ_API_KEY)
            r = client.chat.completions.create(
                model="qwen/qwen3.8-27b", max_tokens=500,
                messages=[
                    {"role": "system", "content": "Summarise the following document in 5 bullet points. No emojis."},
                    {"role": "user", "content": text[:6000]},
                ],
            )
            result = r.choices[0].message.content

        elif action == "code_review":
            code = _read_text_file(path, 6000)
            from groq import Groq
            from config import GROQ_API_KEY
            client = Groq(api_key=GROQ_API_KEY)
            r = client.chat.completions.create(
                model="qwen/qwen3.8-27b", max_tokens=600,
                messages=[
                    {"role": "system", "content": "Review the code. Point out bugs, improvements, and one clear priority. No emojis."},
                    {"role": "user", "content": code},
                ],
            )
            result = r.choices[0].message.content

        elif action == "describe_image":
            from vision_helper import describe_image
            img_bytes = _read_image_bytes(path)
            result = describe_image(img_bytes, filename, "Describe this image in detail.")

        elif action == "jobs_analyse":
            text = ""
            ext = os.path.splitext(filename)[1].lower()
            if ext == ".pdf":
                text = _read_pdf(path, 8000)
            elif ext in (".docx", ".doc"):
                text = _read_docx(path, 8000)
            else:
                text = _read_text_file(path, 8000)
            from job_searcher import analyse_fit, extract_email
            score, analysis = analyse_fit(text, filename)
            email = extract_email(text)
            result = f"Score: {score}\n\n{analysis}\n\nExtracted email: {email or '(none)'}"

        else:
            result = f"No handler for action '{action}'."

    except Exception as e:
        logger.error(f"execute_proposal failed: {e}", exc_info=True)
        result = f"Action failed: {e}"

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        UPDATE proposals SET status = 'executed', result = ?, decided_at = ?
        WHERE id = ?
    """, (result, _now(), proposal_id))
    cursor.execute("UPDATE files SET status = 'processed' WHERE id = ?", (file_id,))
    conn.commit()
    conn.close()

    # Record outcome
    try:
        import outcome_tracker
        outcome_tracker.record(
            feature=f"file_watcher/{action}",
            outcome="success" if not str(result).startswith("Action failed") else "failure",
            duration_ms=0.0,
            role="system",
            input_summary=filename,
        )
    except Exception:
        pass

    return {"status": "ok", "action": action, "result": result}


def dismiss_proposal(proposal_id: int) -> Dict[str, Any]:
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        UPDATE proposals SET status = 'dismissed', decided_at = ?
        WHERE id = ? AND status = 'pending'
    """, (_now(), proposal_id))
    conn.commit()
    changed = cursor.rowcount
    conn.close()
    return {"status": "dismissed"} if changed else {"error": "Not found or already decided."}


# ── Listings ───────────────────────────────────
def list_files(limit: int = 50, status: Optional[str] = None) -> List[Dict[str, Any]]:
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    if status:
        cursor.execute("""
            SELECT id, folder_id, path, filename, extension, size_bytes, detected_at, status
            FROM files WHERE status = ? ORDER BY id DESC LIMIT ?
        """, (status, limit))
    else:
        cursor.execute("""
            SELECT id, folder_id, path, filename, extension, size_bytes, detected_at, status
            FROM files ORDER BY id DESC LIMIT ?
        """, (limit,))
    rows = cursor.fetchall()
    conn.close()
    return [{"id": r[0], "folder_id": r[1], "path": r[2], "filename": r[3],
             "extension": r[4], "size_bytes": r[5], "detected_at": r[6], "status": r[7]}
            for r in rows]


def list_proposals(status: str = "pending", limit: int = 50) -> List[Dict[str, Any]]:
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    if status == "all":
        cursor.execute("""
            SELECT p.id, p.file_id, f.filename, f.path, p.action, p.reason, p.preview,
                   p.result, p.status, p.created_at, p.decided_at
            FROM proposals p JOIN files f ON f.id = p.file_id
            ORDER BY p.id DESC LIMIT ?
        """, (limit,))
    else:
        cursor.execute("""
            SELECT p.id, p.file_id, f.filename, f.path, p.action, p.reason, p.preview,
                   p.result, p.status, p.created_at, p.decided_at
            FROM proposals p JOIN files f ON f.id = p.file_id
            WHERE p.status = ? ORDER BY p.id DESC LIMIT ?
        """, (status, limit))
    rows = cursor.fetchall()
    conn.close()
    return [{"id": r[0], "file_id": r[1], "filename": r[2], "path": r[3],
             "action": r[4], "reason": r[5], "preview": r[6], "result": r[7],
             "status": r[8], "created_at": r[9], "decided_at": r[10]}
            for r in rows]


# ── Watcher thread ─────────────────────────────
def _watch_loop(interval: int):
    logger.info(f"File watcher started (interval {interval}s)")
    while not _watch_stop.is_set():
        try:
            result = scan_folders()
            new = result.get("new_files", 0)
            if new:
                logger.info(f"file watcher: {new} new file(s)")
                for f in result.get("files", []):
                    try:
                        conn = sqlite3.connect(DB_PATH)
                        cursor = conn.cursor()
                        cursor.execute("SELECT id FROM files WHERE path = ?", (f["path"],))
                        row = cursor.fetchone()
                        conn.close()
                        if row:
                            build_proposal(row[0])
                    except Exception as e:
                        logger.warning(f"proposal for {f['path']} failed: {e}")
        except Exception as e:
            logger.error(f"file watcher error: {e}")
        _watch_stop.wait(interval)
    logger.info("File watcher stopped.")


def start_watcher(interval: int = DEFAULT_POLL_INTERVAL):
    global _watch_thread
    if _watch_thread and _watch_thread.is_alive():
        return {"status": "already_running"}
    _watch_stop.clear()
    _watch_thread = threading.Thread(target=_watch_loop, args=(interval,), daemon=True)
    _watch_thread.start()
    return {"status": "started", "interval_seconds": interval}


def stop_watcher():
    _watch_stop.set()
    if _watch_thread:
        _watch_thread.join(timeout=3)
    return {"status": "stopped"}


def watcher_status() -> Dict[str, Any]:
    return {
        "running": _watch_thread is not None and _watch_thread.is_alive(),
    }
