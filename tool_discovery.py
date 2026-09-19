import sqlite3
import json
import logging
import uuid
from datetime import datetime
from groq import Groq
from config import GROQ_API_KEY

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

groq_client = Groq(api_key=GROQ_API_KEY)
DB_PATH = "tools.db"


def init_db():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS tools (
            id TEXT PRIMARY KEY,
            name TEXT,
            tool_type TEXT,
            source_url TEXT,
            description TEXT,
            risk_level TEXT,
            install_guide TEXT,
            original_command TEXT,
            role TEXT,
            status TEXT DEFAULT 'pending',
            test_output TEXT,
            created_at TEXT,
            approved_at TEXT,
            tested_at TEXT,
            promoted_at TEXT,
            completed_at TEXT
        )
    """)
    conn.commit()
    conn.close()


init_db()


def generate_proposal(task_command: str, role: str) -> dict:
    prompt = f"""
    You are Zuko's tool discovery engine. The user tried this task and it failed due to a missing tool.

    TASK: {task_command}

    Identify a specific Python package, GitHub repo, or API that would enable this task.
    Return JSON with:
    {{
        "name": "tool_name",
        "tool_type": "pip" | "repo" | "api",
        "source_url": "https://...",
        "description": "What this tool does",
        "risk_level": "low" | "medium" | "high",
        "install_command": "pip install ..." or "git clone ..." or "configure API key"
    }}
    Only JSON.
    """
    try:
        response = groq_client.chat.completions.create(
            model="qwen/qwen3.8-27b",
            max_tokens=500,
            messages=[{"role": "user", "content": prompt}]
        )
        content = response.choices[0].message.content.strip()
        if content.startswith("```"):
            content = content.split("\n", 1)[1].rsplit("```", 1)[0]
        return json.loads(content)
    except Exception as e:
        logger.error(f"Proposal generation failed: {e}")
        return {
            "name": "unknown_tool",
            "tool_type": "pip",
            "source_url": "",
            "description": "Could not automatically identify a tool.",
            "risk_level": "medium",
            "install_command": ""
        }


def propose_tool(task_command: str, role: str) -> dict:
    proposal = generate_proposal(task_command, role)
    tool_id = str(uuid.uuid4())
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO tools (id, name, tool_type, source_url, description, risk_level, install_guide,
                           original_command, role, status, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'pending', ?)
    """, (tool_id, proposal.get("name", "unknown"),
          proposal.get("tool_type", "pip"),
          proposal.get("source_url", ""),
          proposal.get("description", ""),
          proposal.get("risk_level", "medium"),
          proposal.get("install_command", ""),
          task_command, role, datetime.now().isoformat()))
    conn.commit()
    conn.close()
    proposal["id"] = tool_id
    proposal["status"] = "pending"
    proposal["original_command"] = task_command
    proposal["role"] = role
    return proposal


def get_pending_tools() -> list:
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM tools WHERE status != 'completed' ORDER BY created_at DESC")
        rows = cursor.fetchall()
        conn.close()
        return [{"id": r[0], "name": r[1], "tool_type": r[2], "source_url": r[3],
                 "description": r[4], "risk_level": r[5], "install_guide": r[6],
                 "original_command": r[7], "role": r[8], "status": r[9],
                 "test_output": r[10], "created_at": r[11], "approved_at": r[12],
                 "tested_at": r[13], "promoted_at": r[14], "completed_at": r[15]} for r in rows]
    except Exception as e:
        logger.error(f"Error fetching tools: {e}")
        return []


def _get_tool(tool_id: str) -> dict:
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM tools WHERE id = ?", (tool_id,))
    row = cursor.fetchone()
    conn.close()
    if not row:
        return None
    return {"id": row[0], "name": row[1], "tool_type": row[2], "source_url": row[3],
            "description": row[4], "risk_level": row[5], "install_guide": row[6],
            "original_command": row[7], "role": row[8], "status": row[9],
            "test_output": row[10], "created_at": row[11], "approved_at": row[12],
            "tested_at": row[13], "promoted_at": row[14], "completed_at": row[15]}


def approve_tool(tool_id: str) -> dict:
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("UPDATE tools SET status = 'approved', approved_at = ? WHERE id = ?",
                   (datetime.now().isoformat(), tool_id))
    conn.commit()
    conn.close()
    return {"status": "success", "message": "Tool approved. Ready for testing."}


def test_tool(tool_id: str) -> dict:
    from sandbox_manager import test_task_in_sandbox
    tool = _get_tool(tool_id)
    if not tool:
        return {"status": "error", "message": "Tool not found"}
    tool_spec = {
        "name": tool["name"],
        "tool_type": tool["tool_type"],
        "source_url": tool["source_url"],
        "install_command": tool["install_guide"]
    }
    test_result = test_task_in_sandbox(
        task_command=tool["original_command"],
        tool_spec=tool_spec,
        timeout=60
    )
    if test_result["success"]:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute("UPDATE tools SET status = 'tested', test_output = ?, tested_at = ? WHERE id = ?",
                       (test_result["output"], datetime.now().isoformat(), tool_id))
        conn.commit()
        conn.close()
    else:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute("UPDATE tools SET test_output = ? WHERE id = ?", (test_result["output"], tool_id))
        conn.commit()
        conn.close()
    return test_result


def promote_tool(tool_id: str) -> dict:
    from sandbox_manager import promote_tool_manual_command
    tool = _get_tool(tool_id)
    if not tool:
        return {"status": "error", "message": "Tool not found"}
    cmd = promote_tool_manual_command(tool)
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("UPDATE tools SET status = 'promoted', promoted_at = ? WHERE id = ?",
                   (datetime.now().isoformat(), tool_id))
    conn.commit()
    conn.close()
    return {"status": "success", "command": cmd, "message": "Run this command manually on the host, then retry the task."}


def retry_original_task(tool_id: str, role: str = "member") -> dict:
    import subprocess
    tool = _get_tool(tool_id)
    if not tool:
        return {"status": "error", "message": "Tool not found"}
    try:
        result = subprocess.run(tool["original_command"], shell=True,
                                capture_output=True, text=True, timeout=60)
        if result.returncode == 0:
            conn = sqlite3.connect(DB_PATH)
            cursor = conn.cursor()
            cursor.execute("UPDATE tools SET status = 'completed', completed_at = ? WHERE id = ?",
                           (datetime.now().isoformat(), tool_id))
            conn.commit()
            conn.close()
            return {"status": "success", "result": result.stdout or "Task completed successfully."}
        return {"status": "failed", "result": result.stderr or "Non-zero exit code."}
    except Exception as e:
        return {"status": "error", "result": str(e)}