import subprocess
import sqlite3
import uuid
import logging
from datetime import datetime
from typing import Dict, Any

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

DB_PATH = "sandbox_logs.db"
DEFAULT_IMAGE = "python:3.12-slim"
DNS_SERVER = "8.8.8.8"


def init_db():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS sandbox_logs (
            id TEXT PRIMARY KEY,
            command TEXT,
            tool_name TEXT,
            output TEXT,
            exit_code INTEGER,
            duration_ms REAL,
            status TEXT,
            timestamp TEXT
        )
    """)
    conn.commit()
    conn.close()


init_db()


def _log_sandbox(command, tool_name, output, exit_code, duration_ms, status):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO sandbox_logs (id, command, tool_name, output, exit_code, duration_ms, status, timestamp)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, (str(uuid.uuid4()), command, tool_name, output, exit_code, duration_ms, status, datetime.now().isoformat()))
    conn.commit()
    conn.close()


def _run_docker(docker_cmd, timeout):
    try:
        result = subprocess.run(docker_cmd, capture_output=True, text=True, timeout=timeout)
        output = result.stdout + result.stderr
        exit_code = result.returncode
        status = "success" if exit_code == 0 else "failed"
    except subprocess.TimeoutExpired:
        output = f"Command timed out after {timeout}s"
        exit_code = 124
        status = "timeout"
    except Exception as e:
        output = str(e)
        exit_code = 1
        status = "error"
    return output, exit_code, status


def run_in_sandbox(command: str, timeout: int = 60, image: str = DEFAULT_IMAGE) -> Dict[str, Any]:
    logger.info(f"Running in sandbox: {command}")
    docker_cmd = [
        "docker", "run", "--rm",
        "--network", "none",
        "--dns", DNS_SERVER,
        "--memory", "512m",
        "--cpus", "0.5",
        image,
        "sh", "-c", command
    ]
    output, exit_code, status = _run_docker(docker_cmd, timeout)
    _log_sandbox(command, None, output, exit_code, 0, status)
    return {"output": output, "exit_code": exit_code, "status": status}


def install_tool_in_sandbox(tool_spec: Dict[str, str], timeout: int = 120) -> Dict[str, Any]:
    tool_type = tool_spec.get("tool_type", "pip")
    source = tool_spec.get("source_url", "")
    install_cmd = tool_spec.get("install_command", "")
    if not install_cmd:
        if tool_type == "pip":
            install_cmd = f"pip install {source}"
        elif tool_type == "repo":
            install_cmd = f"git clone {source} /tmp/repo && cd /tmp/repo && pip install -r requirements.txt 2>/dev/null; pip install ."
        else:
            install_cmd = "echo 'API tool needs configuration'"

    logger.info(f"Installing in sandbox: {install_cmd}")
    docker_cmd = [
        "docker", "run", "--rm",
        "--network", "bridge",
        "--dns", DNS_SERVER,
        "--memory", "512m",
        "--cpus", "0.5",
        DEFAULT_IMAGE,
        "sh", "-c", install_cmd
    ]
    output, exit_code, status = _run_docker(docker_cmd, timeout)

    if "Temporary failure in name resolution" in output:
        logger.warning("Bridge DNS failed; retrying with host network.")
        docker_cmd = [
            "docker", "run", "--rm",
            "--network", "host",
            "--memory", "512m",
            "--cpus", "0.5",
            DEFAULT_IMAGE,
            "sh", "-c", install_cmd
        ]
        output, exit_code, status = _run_docker(docker_cmd, timeout)

    _log_sandbox(install_cmd, tool_spec.get("name"), output, exit_code, 0, status)
    return {"output": output, "exit_code": exit_code, "status": status}


def test_task_in_sandbox(task_command: str, tool_spec: Dict[str, str], timeout: int = 60) -> Dict[str, Any]:
    install_result = install_tool_in_sandbox(tool_spec)
    if install_result["status"] != "success":
        return {"success": False, "message": f"Install failed: {install_result['output']}"}
    run_result = run_in_sandbox(task_command, timeout)
    return {"success": run_result["exit_code"] == 0, "output": run_result["output"]}


def promote_tool_manual_command(tool_spec: Dict[str, str]) -> str:
    tool_type = tool_spec.get("tool_type", "pip")
    source = tool_spec.get("source_url", "")
    if tool_type == "pip":
        return f"pip install {source}"
    elif tool_type == "repo":
        return f"git clone {source} && cd {source.split('/')[-1]} && pip install -r requirements.txt && pip install ."
    else:
        return f"Configure API key for {source}"


def get_sandbox_logs(limit: int = 20) -> list:
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM sandbox_logs ORDER BY timestamp DESC LIMIT ?", (limit,))
    rows = cursor.fetchall()
    conn.close()
    return [{"id": r[0], "command": r[1], "tool_name": r[2], "output": r[3],
             "exit_code": r[4], "duration_ms": r[5], "status": r[6], "timestamp": r[7]} for r in rows]