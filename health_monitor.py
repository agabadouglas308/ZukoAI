import time
import os
import sqlite3
import threading
import logging
from dataclasses import dataclass
from datetime import datetime
from typing import Dict, List, Optional

import psutil
import requests

try:
    from config import (
        GROQ_API_KEY, AGNES_API_KEY, TELEGRAM_TOKEN, TELEGRAM_CHAT_ID,
        INSTAGRAM_USERNAME, INSTAGRAM_PASSWORD, AT_API_KEY, AT_USERNAME,
        GMAIL_ADDRESS, GMAIL_PASSWORD
    )
except ImportError:
    GROQ_API_KEY = AGNES_API_KEY = TELEGRAM_TOKEN = TELEGRAM_CHAT_ID = None
    INSTAGRAM_USERNAME = INSTAGRAM_PASSWORD = AT_API_KEY = AT_USERNAME = None
    GMAIL_ADDRESS = GMAIL_PASSWORD = None

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

CHECK_INTERVAL = 30
DB_PATH = "health_logs.db"
ALERT_THRESHOLDS = {"cpu": 90, "memory": 90, "disk_free_mb": 1024}


@dataclass
class CheckResult:
    name: str
    status: str
    latency_ms: float
    message: str
    last_checked: str
    first_failed_at: Optional[str] = None


_previous_status: Dict[str, str] = {}
_latest_results: Dict[str, CheckResult] = {}


def _init_health_db():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS health_checks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT,
            status TEXT,
            latency_ms REAL,
            message TEXT,
            first_failed_at TEXT,
            last_checked TEXT
        )
    """)
    conn.commit()
    conn.close()


def _store_result(result: CheckResult):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO health_checks (name, status, latency_ms, message, first_failed_at, last_checked)
        VALUES (?, ?, ?, ?, ?, ?)
    """, (result.name, result.status, result.latency_ms, result.message,
          result.first_failed_at, result.last_checked))
    conn.commit()
    conn.close()


def _get_recent_history(limit=20):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        SELECT name, status, latency_ms, message, first_failed_at, last_checked
        FROM health_checks ORDER BY id DESC LIMIT ?
    """, (limit,))
    rows = cursor.fetchall()
    conn.close()
    return rows


def _mk_result(name, status, latency_ms, message):
    now = datetime.now().isoformat()
    prev = _previous_status.get(name, "healthy")
    first_failed = None
    if status != "healthy":
        if prev == "healthy":
            first_failed = now
        else:
            first_failed = _latest_results.get(name).first_failed_at if name in _latest_results else now
    else:
        first_failed = None
    _previous_status[name] = status
    return CheckResult(name=name, status=status, latency_ms=latency_ms,
                       message=message, last_checked=now, first_failed_at=first_failed)


def _check_groq_api():
    start = time.time()
    try:
        from groq import Groq
        client = Groq(api_key=GROQ_API_KEY)
        client.models.list()
        return _mk_result("Groq API Key", "healthy", (time.time() - start) * 1000, "Key valid.")
    except Exception as e:
        return _mk_result("Groq API Key", "critical", (time.time() - start) * 1000, f"Key invalid: {e}")


def _check_agnes_api():
    start = time.time()
    try:
        return _mk_result("Agnes AI Key", "healthy", (time.time() - start) * 1000, "Key present.")
    except Exception as e:
        return _mk_result("Agnes AI Key", "critical", (time.time() - start) * 1000, f"Error: {e}")


def _check_telegram_api():
    start = time.time()
    try:
        url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/getMe"
        resp = requests.get(url, timeout=5)
        if resp.status_code == 200:
            return _mk_result("Telegram Bot", "healthy", (time.time() - start) * 1000, "Bot token valid.")
        return _mk_result("Telegram Bot", "critical", (time.time() - start) * 1000, f"HTTP {resp.status_code}")
    except Exception as e:
        return _mk_result("Telegram Bot", "critical", (time.time() - start) * 1000, f"Error: {e}")


def _check_instagram():
    start = time.time()
    try:
        from instagrapi import Client
        client = Client()
        if os.path.exists("instagram_session.json"):
            client.load_settings("instagram_session.json")
            return _mk_result("Instagram", "healthy", (time.time() - start) * 1000, "Session exists.")
        return _mk_result("Instagram", "degraded", (time.time() - start) * 1000, "No session file.")
    except Exception as e:
        return _mk_result("Instagram", "critical", (time.time() - start) * 1000, f"Error: {e}")


def _check_africastalking():
    start = time.time()
    try:
        return _mk_result("Africa's Talking", "healthy", (time.time() - start) * 1000, "Key present.")
    except Exception as e:
        return _mk_result("Africa's Talking", "critical", (time.time() - start) * 1000, f"Error: {e}")


def _check_gmail():
    start = time.time()
    try:
        return _mk_result("Gmail", "healthy", (time.time() - start) * 1000, "Email present.")
    except Exception as e:
        return _mk_result("Gmail", "critical", (time.time() - start) * 1000, f"Error: {e}")


def _check_db_integrity(db_path):
    start = time.time()
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        cursor.execute("PRAGMA integrity_check")
        result = cursor.fetchone()[0]
        conn.close()
        if result == "ok":
            return _mk_result(f"DB: {os.path.basename(db_path)}", "healthy", (time.time() - start) * 1000, "Integrity OK.")
        return _mk_result(f"DB: {os.path.basename(db_path)}", "critical", (time.time() - start) * 1000, f"Failed: {result}")
    except Exception as e:
        return _mk_result(f"DB: {os.path.basename(db_path)}", "critical", (time.time() - start) * 1000, f"Error: {e}")


def _check_all_databases():
    dbs = [
        "jarvis.db", "mcac.db", "alarms.db", "analytics.db",
        "scheduled_posts.db", "whatsapp_statuses.db", "youtube_videos.db",
        "owner_memory.db", "admin_memory.db", "member_memory.db", "user_memory.db",
        "goals.db", "tools.db", "sandbox_logs.db",
    ]
    results = []
    for db in dbs:
        if os.path.exists(db):
            results.append(_check_db_integrity(db))
    return results


def _check_feature_weather():
    start = time.time()
    try:
        from weather import get_current_weather
        data = get_current_weather()
        if data and isinstance(data, dict):
            return _mk_result("Weather", "healthy", (time.time() - start) * 1000, "API returns data.")
        return _mk_result("Weather", "critical", (time.time() - start) * 1000, "No data.")
    except Exception as e:
        return _mk_result("Weather", "critical", (time.time() - start) * 1000, f"Error: {e}")


def _check_feature_email():
    start = time.time()
    try:
        from email_agent import generate_email
        result = generate_email("test", "short")
        if result:
            return _mk_result("Email", "healthy", (time.time() - start) * 1000, "Draft OK.")
        return _mk_result("Email", "critical", (time.time() - start) * 1000, "Empty draft.")
    except Exception as e:
        return _mk_result("Email", "critical", (time.time() - start) * 1000, f"Error: {e}")


def _check_feature_alarms():
    start = time.time()
    try:
        from alarm_system import get_alarms
        alarms = get_alarms()
        return _mk_result("Alarms", "healthy", (time.time() - start) * 1000, f"{len(alarms)} alarms.")
    except Exception as e:
        return _mk_result("Alarms", "critical", (time.time() - start) * 1000, f"Error: {e}")


def _check_feature_memory():
    start = time.time()
    try:
        from memory import get_memory_summary
        summary = get_memory_summary("owner")
        if summary:
            return _mk_result("Memory", "healthy", (time.time() - start) * 1000, "Memory OK.")
        return _mk_result("Memory", "critical", (time.time() - start) * 1000, "No summary.")
    except Exception as e:
        return _mk_result("Memory", "critical", (time.time() - start) * 1000, f"Error: {e}")


def _check_feature_image_gen():
    start = time.time()
    try:
        import image_generator
        return _mk_result("Image Generator", "healthy", (time.time() - start) * 1000, "Module loads.")
    except Exception as e:
        return _mk_result("Image Generator", "critical", (time.time() - start) * 1000, f"Error: {e}")


def _check_feature_command_centre():
    start = time.time()
    try:
        from command_centre import process_command
        result = process_command("ping", callback=None)
        if result and result.strip():
            return _mk_result("Command Centre", "healthy", (time.time() - start) * 1000, "Ping OK.")
        return _mk_result("Command Centre", "critical", (time.time() - start) * 1000, "Empty ping.")
    except Exception as e:
        return _mk_result("Command Centre", "critical", (time.time() - start) * 1000, f"Error: {e}")


def _check_system_resources():
    start = time.time()
    try:
        cpu = psutil.cpu_percent(interval=0.5)
        mem = psutil.virtual_memory().percent
        disk = psutil.disk_usage("/")
        free_mb = disk.free / (1024 ** 2)
        cpu_result = _mk_result("CPU Usage",
                                "critical" if cpu > ALERT_THRESHOLDS["cpu"] else "healthy",
                                (time.time() - start) * 1000, f"CPU {cpu}%")
        mem_result = _mk_result("Memory Usage",
                                "critical" if mem > ALERT_THRESHOLDS["memory"] else "healthy",
                                (time.time() - start) * 1000, f"Memory {mem}%")
        disk_result = _mk_result("Disk Free",
                                 "critical" if free_mb < ALERT_THRESHOLDS["disk_free_mb"] else "healthy",
                                 (time.time() - start) * 1000, f"{free_mb:.0f} MB free")
        return [cpu_result, mem_result, disk_result]
    except Exception as e:
        return [_mk_result("System Resources", "critical", 0, f"Error: {e}")]


def _check_ai_model():
    start = time.time()
    try:
        from groq import Groq
        client = Groq(api_key=GROQ_API_KEY)
        response = client.chat.completions.create(
            model="qwen/qwen3.8-27b",
            messages=[{"role": "user", "content": "ping"}],
            max_tokens=5
        )
        if response.choices:
            return _mk_result("AI Model", "healthy", (time.time() - start) * 1000, "Model responds.")
        return _mk_result("AI Model", "critical", (time.time() - start) * 1000, "No response.")
    except Exception as e:
        return _mk_result("AI Model", "critical", (time.time() - start) * 1000, f"Error: {e}")




def _check_outcome_patterns():
    """Surface feature failure patterns as a health check."""
    start = time.time()
    try:
        import outcome_tracker
        signals = outcome_tracker.detect_patterns(timeframe="24h")
        if not signals:
            return _mk_result(
                "Feature Patterns",
                "healthy",
                (time.time() - start) * 1000,
                "No failure patterns in the last 24h."
            )
        critical = [s for s in signals if s.get("severity") == "critical"]
        warn = [s for s in signals if s.get("severity") == "warning"]
        status = "critical" if critical else "degraded"
        detail = "; ".join([f"{s['feature']}: {s['detail']}" for s in signals[:3]])
        return _mk_result(
            "Feature Patterns",
            status,
            (time.time() - start) * 1000,
            detail
        )
    except Exception as e:
        return _mk_result("Feature Patterns", "critical", 0, f"Error: {e}")


def _check_disabled_features():
    """Report any auto-disabled features."""
    start = time.time()
    try:
        import outcome_tracker
        board = outcome_tracker.get_feature_scoreboard("all")
        disabled = [f for f in board if f.get("disabled")]
        if not disabled:
            return _mk_result("Disabled Features", "healthy",
                              (time.time() - start) * 1000, "None disabled.")
        detail = "; ".join([f"{f['feature']} ({f.get('disabled_reason','')})" for f in disabled[:3]])
        return _mk_result("Disabled Features", "degraded",
                          (time.time() - start) * 1000, detail)
    except Exception as e:
        return _mk_result("Disabled Features", "critical", 0, f"Error: {e}")


def _collect_checks():
    results = []
    if GROQ_API_KEY:
        results.append(_check_groq_api())
        results.append(_check_ai_model())
    if AGNES_API_KEY:
        results.append(_check_agnes_api())
    if TELEGRAM_TOKEN:
        results.append(_check_telegram_api())
    if INSTAGRAM_USERNAME and INSTAGRAM_PASSWORD:
        results.append(_check_instagram())
    if AT_API_KEY and AT_USERNAME:
        results.append(_check_africastalking())
    if GMAIL_ADDRESS and GMAIL_PASSWORD:
        results.append(_check_gmail())
    results.extend(_check_all_databases())
    results.append(_check_feature_weather())
    results.append(_check_feature_email())
    results.append(_check_feature_alarms())
    results.append(_check_feature_memory())
    results.append(_check_feature_image_gen())
    results.append(_check_feature_command_centre())
    results.append(_check_outcome_patterns())
    results.append(_check_disabled_features())
    results.extend(_check_system_resources())
    return results


class HealthMonitor:
    def __init__(self, interval=CHECK_INTERVAL):
        self.interval = interval
        self._running = False
        self._thread = None
        _init_health_db()

    def start(self):
        if self._running:
            return
        self._running = True
        self._thread = threading.Thread(target=self._run_loop, daemon=True)
        self._thread.start()
        logger.info("Health monitor started.")

    def stop(self):
        self._running = False
        if self._thread:
            self._thread.join(timeout=2)
        logger.info("Health monitor stopped.")

    def _run_loop(self):
        while self._running:
            try:
                results = _collect_checks()
                for result in results:
                    _latest_results[result.name] = result
                    _store_result(result)
                    if result.status == "critical" and result.first_failed_at:
                        logger.critical(f"Health Alert: {result.name} is critical - {result.message}")
            except Exception as e:
                logger.error(f"Health check error: {e}")
            time.sleep(self.interval)

    def get_snapshot(self) -> List[dict]:
        return [vars(r) for r in _latest_results.values()]

    def get_history(self, limit=20):
        return _get_recent_history(limit)


monitor = HealthMonitor()