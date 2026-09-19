"""
Plugin Manager.

Extends Tool Discovery from "propose and install" to "install and use
mid-session". Once approved, the package is pip-installed into the live
venv, the import cache is invalidated, and the module is imported and
registered. No restart required.
"""
import os
import sys
import json
import time
import sqlite3
import logging
import importlib
import subprocess
import threading
from datetime import datetime
from typing import Optional, List, Dict, Any, Callable

from groq import Groq
from config import GROQ_API_KEY

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

groq_client = Groq(api_key=GROQ_API_KEY)
MODEL = "qwen/qwen3.8-27b"
DB_PATH = "plugins.db"

_install_lock = threading.Lock()

# Cached Python callables loaded at runtime
_loaded: Dict[str, Any] = {}


def init_db():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS plugins (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL,
            package TEXT NOT NULL,
            description TEXT,
            entry_module TEXT NOT NULL,
            entry_function TEXT,
            capabilities TEXT,
            installed INTEGER DEFAULT 0,
            last_used TEXT,
            created_at TEXT
        )
    """)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS installs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            plugin_name TEXT NOT NULL,
            package TEXT NOT NULL,
            status TEXT DEFAULT 'pending',
            output TEXT,
            requested_at TEXT,
            completed_at TEXT
        )
    """)
    conn.commit()
    conn.close()


init_db()


def _now() -> str:
    return datetime.now().isoformat()


# ── Suggestion ──────────────────────────────────
SUGGEST_SYS = """You suggest Python packages for a task.

Return strict JSON only:
{
  "name": "short_snake_case_id",
  "package": "pip package name",
  "description": "one short line",
  "entry_module": "the importable module name",
  "entry_function": "optional function name inside the module, or null",
  "capabilities": ["short phrase 1", "short phrase 2"]
}

Rules:
- Only suggest well maintained packages.
- If no well known package exists, return {"error": "no_package_found"}.
- entry_module is what you import, e.g. 'pdfplumber'.
- entry_function is null if the module is used as a library rather than a single function.
"""


def suggest_plugin(task_description: str) -> Dict[str, Any]:
    try:
        r = groq_client.chat.completions.create(
            model=MODEL, max_tokens=400,
            messages=[
                {"role": "system", "content": SUGGEST_SYS},
                {"role": "user", "content": f"Task: {task_description}"},
            ],
        )
        raw = r.choices[0].message.content.strip()
        if raw.startswith("```"):
            raw = raw.split("\n", 1)[1].rsplit("```", 1)[0]
        parsed = json.loads(raw)
        if "error" in parsed:
            return {"error": parsed["error"]}
        return parsed
    except Exception as e:
        logger.error(f"suggest_plugin failed: {e}")
        return {"error": str(e)}


# ── Registration ────────────────────────────────
def register_plugin(name: str, package: str, entry_module: str,
                    entry_function: Optional[str] = None,
                    description: str = "",
                    capabilities: Optional[List[str]] = None) -> Dict[str, Any]:
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO plugins (name, package, description, entry_module, entry_function,
                             capabilities, installed, created_at)
        VALUES (?, ?, ?, ?, ?, ?, 0, ?)
        ON CONFLICT(name) DO UPDATE SET
            package = excluded.package,
            entry_module = excluded.entry_module,
            entry_function = excluded.entry_function,
            description = excluded.description,
            capabilities = excluded.capabilities
    """, (name, package, description, entry_module, entry_function,
          json.dumps(capabilities or []), _now()))
    conn.commit()
    conn.close()
    return {"status": "registered", "name": name}


def _get_plugin(name: str) -> Optional[Dict[str, Any]]:
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        SELECT id, name, package, description, entry_module, entry_function,
               capabilities, installed, last_used, created_at
        FROM plugins WHERE name = ?
    """, (name,))
    row = cursor.fetchone()
    conn.close()
    if not row:
        return None
    try:
        caps = json.loads(row[6]) if row[6] else []
    except Exception:
        caps = []
    return {"id": row[0], "name": row[1], "package": row[2], "description": row[3],
            "entry_module": row[4], "entry_function": row[5], "capabilities": caps,
            "installed": bool(row[7]), "last_used": row[8], "created_at": row[9]}


def list_plugins() -> List[Dict[str, Any]]:
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        SELECT name, package, description, entry_module, entry_function,
               capabilities, installed, last_used, created_at
        FROM plugins ORDER BY installed DESC, name
    """)
    rows = cursor.fetchall()
    conn.close()
    out = []
    for r in rows:
        try:
            caps = json.loads(r[5]) if r[5] else []
        except Exception:
            caps = []
        out.append({"name": r[0], "package": r[1], "description": r[2],
                    "entry_module": r[3], "entry_function": r[4],
                    "capabilities": caps, "installed": bool(r[6]),
                    "last_used": r[7], "created_at": r[8]})
    return out


def search_plugins(query: str) -> List[Dict[str, Any]]:
    q = query.lower()
    hits = []
    for p in list_plugins():
        haystack = f"{p['name']} {p['description']} {' '.join(p['capabilities'])}".lower()
        if q in haystack:
            hits.append(p)
    return hits


# ── Install ─────────────────────────────────────
def _pip_install(package: str, timeout: int = 240) -> Dict[str, Any]:
    """Run pip install inside the running venv, no restart required."""
    cmd = [sys.executable, "-m", "pip", "install", "--no-cache-dir", package]
    logger.info(f"plugin_manager: running {' '.join(cmd)}")
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        ok = result.returncode == 0
        output = (result.stdout + "\n" + result.stderr)[-3000:]
        return {"ok": ok, "output": output, "exit_code": result.returncode}
    except subprocess.TimeoutExpired:
        return {"ok": False, "output": f"pip timed out after {timeout}s", "exit_code": 124}
    except Exception as e:
        return {"ok": False, "output": str(e), "exit_code": 1}


def _reload_python_imports():
    """Invalidate caches so newly installed packages are importable."""
    try:
        importlib.invalidate_caches()
    except Exception:
        pass


def install_plugin(name: str) -> Dict[str, Any]:
    """Install the registered plugin's package and load it."""
    plugin = _get_plugin(name)
    if not plugin:
        return {"error": f"Plugin '{name}' not registered."}

    with _install_lock:
        # log install attempt
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO installs (plugin_name, package, status, requested_at)
            VALUES (?, ?, 'running', ?)
        """, (plugin["name"], plugin["package"], _now()))
        install_id = cursor.lastrowid
        conn.commit()
        conn.close()

        result = _pip_install(plugin["package"])
        _reload_python_imports()

        status = "installed" if result["ok"] else "failed"

        # try to import the entry module
        loaded_ok = False
        error_msg = ""
        if result["ok"]:
            try:
                mod = importlib.import_module(plugin["entry_module"])
                if plugin["entry_function"]:
                    fn = getattr(mod, plugin["entry_function"], None)
                    if fn is None:
                        raise AttributeError(
                            f"{plugin['entry_module']} has no '{plugin['entry_function']}'"
                        )
                    _loaded[plugin["name"]] = fn
                else:
                    _loaded[plugin["name"]] = mod
                loaded_ok = True
            except Exception as e:
                error_msg = f"import failed: {e}"
                logger.error(error_msg)

        if loaded_ok:
            conn = sqlite3.connect(DB_PATH)
            cursor = conn.cursor()
            cursor.execute("UPDATE plugins SET installed = 1 WHERE name = ?", (name,))
            conn.commit()
            conn.close()

        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute("""
            UPDATE installs SET status = ?, output = ?, completed_at = ?
            WHERE id = ?
        """, (status if loaded_ok else "failed",
              (result["output"] + ("\n" + error_msg if error_msg else ""))[-3000:],
              _now(), install_id))
        conn.commit()
        conn.close()

    return {
        "status": "ok" if loaded_ok else "error",
        "plugin": name,
        "package": plugin["package"],
        "loaded": loaded_ok,
        "error": error_msg or None,
        "install_output": result["output"][-600:],
    }


# ── Invoke ──────────────────────────────────────
def invoke_plugin(name: str, *args, **kwargs) -> Any:
    """
    Call a loaded plugin. If the plugin exposes an entry_function, that function
    is called with args/kwargs. Otherwise the module itself is returned.
    """
    if name not in _loaded:
        plugin = _get_plugin(name)
        if not plugin or not plugin["installed"]:
            raise RuntimeError(f"Plugin '{name}' is not installed.")
        # Try to load now
        try:
            mod = importlib.import_module(plugin["entry_module"])
            if plugin["entry_function"]:
                fn = getattr(mod, plugin["entry_function"], None)
                if fn is None:
                    raise RuntimeError(f"Function '{plugin['entry_function']}' not found.")
                _loaded[name] = fn
            else:
                _loaded[name] = mod
        except Exception as e:
            raise RuntimeError(f"Plugin '{name}' could not be loaded: {e}")

    target = _loaded[name]
    if callable(target):
        return target(*args, **kwargs)
    return target


def is_loaded(name: str) -> bool:
    return name in _loaded


# ── High level: ensure capability ───────────────
def ensure_capability(task_description: str,
                      auto_propose: bool = True) -> Dict[str, Any]:
    """
    1. Search registered plugins for the task.
    2. If a matching plugin is installed, return it.
    3. If suggested, register it and (optionally) propose installation via HITL.
    """
    # try existing
    hits = search_plugins(task_description)
    for h in hits:
        if h["installed"]:
            return {"status": "available", "plugin": h["name"], "reused": True}

    # suggest
    suggestion = suggest_plugin(task_description)
    if "error" in suggestion:
        return {"status": "no_suggestion", "error": suggestion["error"]}

    name = suggestion["name"]
    register_plugin(
        name=name,
        package=suggestion["package"],
        entry_module=suggestion["entry_module"],
        entry_function=suggestion.get("entry_function"),
        description=suggestion.get("description", ""),
        capabilities=suggestion.get("capabilities", []),
    )

    result = {"status": "registered", "plugin": name,
              "package": suggestion["package"],
              "description": suggestion.get("description", "")}

    if auto_propose:
        try:
            import hitl_queue
            hitl_queue.propose(
                source="plugin",
                title=f"Install plugin: {name} ({suggestion['package']})",
                description=f"Task: {task_description[:120]}",
                payload={"plugin_name": name},
                risk_level="medium",
                dedupe_key=f"plugin_install_{name}",
            )
            result["status"] = "pending_approval"
            result["hitl"] = "queued"
        except Exception as e:
            result["hitl_error"] = str(e)

    return result


# ── Introspection ───────────────────────────────
def list_installs(limit: int = 50) -> List[Dict[str, Any]]:
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        SELECT id, plugin_name, package, status, output, requested_at, completed_at
        FROM installs ORDER BY id DESC LIMIT ?
    """, (limit,))
    rows = cursor.fetchall()
    conn.close()
    return [{"id": r[0], "plugin_name": r[1], "package": r[2], "status": r[3],
             "output": r[4], "requested_at": r[5], "completed_at": r[6]}
            for r in rows]


def unload_all():
    """Clear loaded module cache (does not uninstall)."""
    _loaded.clear()
    return {"status": "unloaded"}
