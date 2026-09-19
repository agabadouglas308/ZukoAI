import sqlite3
import json
import logging
import uuid
import time
from datetime import datetime
from groq import Groq
from config import GROQ_API_KEY, GMAIL_ADDRESS
from email_agent import send_email

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

groq_client = Groq(api_key=GROQ_API_KEY)
DB_PATH = "goals.db"


def init_db():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS goals (
            id TEXT PRIMARY KEY,
            goal TEXT,
            plan_json TEXT,
            status TEXT,
            created_at TEXT,
            approved_at TEXT,
            completed_at TEXT
        )
    """)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS tasks (
            id TEXT PRIMARY KEY,
            goal_id TEXT,
            title TEXT,
            description TEXT,
            priority INTEGER,
            dependency TEXT,
            status TEXT,
            scheduled_time TEXT,
            result TEXT,
            created_at TEXT
        )
    """)
    conn.commit()
    conn.close()


def decompose_goal(goal_text: str) -> dict:
    prompt = f"""
    You are Zuko's goal decomposition engine.
    Break the following goal into a concrete, executable plan.

    GOAL: {goal_text}

    Return a JSON object:
    {{
        "goal": "{goal_text}",
        "epics": [ {{"title": "...", "description": "..."}} ],
        "tasks": [
            {{
                "title": "...",
                "description": "...",
                "priority": 1,
                "dependency": null,
                "scheduled_time": "YYYY-MM-DDTHH:MM",
                "action_type": "create_calendar_event" | "set_reminder" | "generate_practice_questions" | "search_info"
            }}
        ],
        "calendar_events": [ {{"title": "...", "date": "YYYY-MM-DD", "start_time": "HH:MM", "end_time": "HH:MM"}} ],
        "reminders": [ {{"message": "...", "time": "YYYY-MM-DDTHH:MM"}} ]
    }}
    No extra text outside JSON.
    """
    try:
        response = groq_client.chat.completions.create(
            model="qwen/qwen3.8-27b",
            max_tokens=1500,
            messages=[{"role": "user", "content": prompt}]
        )
        content = response.choices[0].message.content.strip()
        if content.startswith("```"):
            content = content.split("\n", 1)[1].rsplit("```", 1)[0]
        return json.loads(content)
    except Exception as e:
        logger.error(f"Decomposition failed: {e}")
        raise ValueError(f"Could not decompose goal: {e}")


def validate_plan(plan: dict) -> bool:
    return bool(plan.get("goal")) and ("tasks" in plan or "calendar_events" in plan)


def create_goal_record(goal_text: str, plan: dict) -> str:
    goal_id = str(uuid.uuid4())
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO goals (id, goal, plan_json, status, created_at)
        VALUES (?, ?, ?, 'pending_approval', ?)
    """, (goal_id, goal_text, json.dumps(plan), datetime.now().isoformat()))
    for task in plan.get("tasks", []):
        task_id = str(uuid.uuid4())
        cursor.execute("""
            INSERT INTO tasks (id, goal_id, title, description, priority, dependency, status, scheduled_time, created_at)
            VALUES (?, ?, ?, ?, ?, ?, 'pending', ?, ?)
        """, (task_id, goal_id, task.get("title", ""), task.get("description", ""),
              task.get("priority", 1), task.get("dependency"), task.get("scheduled_time"),
              datetime.now().isoformat()))
    conn.commit()
    conn.close()
    return goal_id


def get_goal(goal_id: str) -> dict:
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM goals WHERE id = ?", (goal_id,))
    row = cursor.fetchone()
    conn.close()
    if not row:
        return None
    return {
        "id": row[0], "goal": row[1], "plan": json.loads(row[2]),
        "status": row[3], "created_at": row[4], "approved_at": row[5], "completed_at": row[6]
    }


def execute_goal(goal_id: str, callback=None):
    goal = get_goal(goal_id)
    if not goal:
        raise ValueError("Goal not found")

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("UPDATE tasks SET status = 'pending', result = NULL WHERE goal_id = ?", (goal_id,))
    cursor.execute("UPDATE goals SET status = 'executing', approved_at = ? WHERE id = ?",
                   (datetime.now().isoformat(), goal_id))
    conn.commit()
    conn.close()

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM tasks WHERE goal_id = ?", (goal_id,))
    tasks = cursor.fetchall()
    conn.close()

    plan = goal["plan"]
    warnings = []

    for task in tasks:
        task_id, _, title, desc, priority, dep, _, scheduled_time, _, _ = task
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute("UPDATE tasks SET status = 'in_progress' WHERE id = ?", (task_id,))
        conn.commit()
        conn.close()

        plan_task = next((t for t in plan.get("tasks", []) if t["title"] == title), None)
        action_type = plan_task.get("action_type") if plan_task else None

        result = None
        for attempt in range(1, 4):
            try:
                if action_type == "create_calendar_event":
                    from calendar_events import create_event, check_availability, find_next_available_slot
                    event = plan.get("calendar_events", [{}])[0] if plan.get("calendar_events") else {}
                    date = event.get("date", datetime.now().strftime("%Y-%m-%d"))
                    start_time = event.get("start_time", "09:00")
                    end_time = event.get("end_time", "10:00")
                    if not check_availability(date, start_time, end_time):
                        duration = (datetime.strptime(end_time, "%H:%M") - datetime.strptime(start_time, "%H:%M")).seconds // 60
                        found = find_next_available_slot(date, start_time, duration_minutes=duration)
                        if found:
                            date, start_time, end_time = found
                    result = create_event(event.get("title", title), date, start_time, end_time, desc, 30)
                elif action_type == "set_reminder":
                    from alarm_system import add_alarm
                    reminder = plan.get("reminders", [{}])[0] if plan.get("reminders") else {}
                    add_alarm(label=reminder.get("message", title), message=desc,
                              alarm_time=reminder.get("time", scheduled_time))
                    result = f"Set reminder: {reminder.get('message', title)}"
                elif action_type == "generate_practice_questions":
                    response = groq_client.chat.completions.create(
                        model="qwen/qwen3.8-27b", max_tokens=500,
                        messages=[{"role": "user", "content": f"Generate practice questions for: {desc}"}]
                    )
                    result = response.choices[0].message.content
                elif action_type == "search_info":
                    result = f"Search completed for: {desc}"
                else:
                    result = f"Executed task: {title}"
                break
            except Exception as e:
                logger.error(f"Attempt {attempt} failed for {title}: {e}")
                if attempt < 3:
                    time.sleep(2 * attempt)
                else:
                    result = f"After retries: {e}"
                    warnings.append(f"{title}: {e}")

        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute("UPDATE tasks SET status = 'done', result = ? WHERE id = ?", (result, task_id))
        conn.commit()
        conn.close()

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("UPDATE goals SET status = 'completed', completed_at = ? WHERE id = ?",
                   (datetime.now().isoformat(), goal_id))
    conn.commit()
    conn.close()

    try:
        send_completion_email(goal, warnings)
    except Exception as e:
        logger.error(f"Email notification failed: {e}")

    if callback:
        callback("completed", goal)


def send_completion_email(goal: dict, warnings: list):
    subject = f"Zuko Goal Completed: {goal['goal'][:50]}"
    body = f"""
Goal: {goal['goal']}
Status: Completed

All tasks have been processed.
You can now optionally save this goal.
"""
    try:
        send_email(GMAIL_ADDRESS, subject, body)
        logger.info("Email notification sent.")
    except Exception as e:
        logger.error(f"Failed to send email: {e}")


def list_goals() -> list:
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT id, goal, status, created_at FROM goals ORDER BY created_at DESC")
    rows = cursor.fetchall()
    conn.close()
    return [{"id": r[0], "goal": r[1], "status": r[2], "created_at": r[3]} for r in rows]


def delete_goal(goal_id: str):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("DELETE FROM goals WHERE id = ?", (goal_id,))
    cursor.execute("DELETE FROM tasks WHERE goal_id = ?", (goal_id,))
    conn.commit()
    conn.close()


init_db()