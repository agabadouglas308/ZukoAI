from groq import Groq
from email_gmail import send_email
import sqlite3
import schedule
import threading
import time
from datetime import datetime
from config import GROQ_API_KEY, GMAIL_ADDRESS
import pyttsx3

groq_client = Groq(api_key=GROQ_API_KEY)

engine = pyttsx3.init()
engine.setProperty("rate", 150)

class SpeechEngineError(Exception):
    pass

def speak(text):
    try:
        engine.say(text)
        engine.runAndWait()
    except Exception as engine_err:
        raise SpeechEngineError(f"An error occurred in the speech engine: {engine_err}")

def setup_database():
    conn   = sqlite3.connect("assignments.db")
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS assignments (
            id          INTEGER PRIMARY KEY,
            course      TEXT,
            title       TEXT,
            description TEXT,
            due_date    TEXT,
            priority    TEXT,
            status      TEXT DEFAULT 'pending',
            date_added  TEXT
        )
    """)
    conn.commit()
    conn.close()

setup_database()

def ask_ai(prompt, retries=3):
    for _ in range(retries):
        try:
            response = groq_client.chat.completions.create(
                model="openai/gpt-oss-120b",
                max_tokens=512,
                timeout=30,
                messages=[
                    {
                        "role": "system",
                        "content": """You are Zuko helping
                        Douglas — a software engineering
                        student in Uganda — manage his
                        assignments effectively."""
                    },
                    {"role": "user", "content": prompt}
                ]
            )
            return response.choices[0].message.content
        except sqlite3.Error as db_err:
            print(f"Database error: {db_err}")
        except TimeoutError as timeout_err:
            print(f"Timeout error in ask_ai: {timeout_err}")

def add_assignment(
    course, title, description,
    due_date, priority
):
    conn   = sqlite3.connect("assignments.db")
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO assignments
        (course, title, description,
         due_date, priority, date_added)
        VALUES (?, ?, ?, ?, ?, ?)
    """, (
        course, title, description,
        due_date, priority,
        datetime.now().strftime("%Y-%m-%d")
    ))
    conn.commit()
    conn.close()

def get_assignments(status=None):
    conn   = sqlite3.connect("assignments.db")
    cursor = conn.cursor()
    if status:
        cursor.execute("""
            SELECT * FROM assignments
            WHERE status = ?
            ORDER BY due_date ASC
        """, (status,))
    else:
        cursor.execute("""
            SELECT * FROM assignments
            ORDER BY due_date ASC
        """)
    assignments = cursor.fetchall()
    conn.close()
    return assignments

def mark_complete(assignment_id):
    conn   = sqlite3.connect("assignments.db")
    cursor = conn.cursor()
    cursor.execute("""
        UPDATE assignments
        SET status = 'completed'
        WHERE id = ?
    """, (assignment_id,))
    conn.commit()
    conn.close()

def delete_assignment(assignment_id):
    conn   = sqlite3.connect("assignments.db")
    cursor = conn.cursor()
    cursor.execute(
        "DELETE FROM assignments WHERE id = ?",
        (assignment_id,)
    )
    conn.commit()
    conn.close()

def days_remaining(due_date):
    try:
        due  = datetime.strptime(due_date, "%Y-%m-%d")
        diff = (due - datetime.now()).days
        return diff
    except ValueError as ve:
        print(f"Date parsing error: {ve}")
        return 0

def get_ai_help(title, description, due_date):
    days = days_remaining(due_date)
    return ask_ai(f"""
    Help Douglas with this assignment:
    TITLE: {title}
    DESCRIPTION: {description}
    DUE IN: {days} days

    Provide:
    1. APPROACH: Step by step plan
    2. TIME ESTIMATE: Hours per step
    3. KEY CONCEPTS: What to study
    4. TIP: One productivity tip
    Under 200 words.
    """)

def send_reminder(assignment, days_left):
    course   = assignment[1]
    title    = assignment[2]
    due_date = assignment[4]
    priority = assignment[5]

    emoji   = "🚨" if days_left == 1 else "⚠️"
    urgency = "TOMORROW" if days_left == 1 else "in 3 days"

    subject = f"{emoji} Assignment Due {urgency}: {title}"
    body    = f"""
Hi Douglas,

{emoji} ASSIGNMENT DUE {urgency.upper()}

Course   : {course}
Title    : {title}
Due Date : {due_date}
Priority : {priority}
Days Left: {days_left}

Log into Zuko to get AI help or mark complete.

Keep going Douglas.
Zuko 🤖
    """

    try:
        send_email(GMAIL_ADDRESS, subject, body)
        speak(
            f"Douglas reminder. {course} assignment "
            f"{title} is due {urgency}."
        )
        print(f"Reminder sent for: {title}")
    except ConnectionError as conn_err:
        print(f"Connection error in send_reminder: {conn_err}")
    except sqlite3.Error as db_err:
        print(f"Database error: {db_err}")

def check_reminders():
    try:
        assignments = get_assignments(status="pending")
        for a in assignments:
            due_date = a[4]
            if not due_date or not isinstance(due_date, str):
                print(f"Invalid due date for assignment: {a}")
                continue

            days = days_remaining(due_date)
            if days in [3, 1]:
                send_reminder(a, days)
    except sqlite3.OperationalError as db_err:
        print(f"Database error: {db_err}")

def get_semester_summary():
    conn   = sqlite3.connect("assignments.db")
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM assignments")
    total = cursor.fetchone()[0]
    cursor.execute(
        "SELECT COUNT(*) FROM assignments WHERE status='completed'"
    )
    completed = cursor.fetchone()[0]
    cursor.execute("""
        SELECT COUNT(*) FROM assignments
        WHERE status='pending' AND due_date < date('now')
    """)
    overdue = cursor.fetchone()[0]
    conn.close()
    pending = total - completed
    rate    = (completed / total * 100) if total > 0 else 0
    return {
        "total"    : total,
        "completed": completed,
        "pending"  : pending,
        "overdue"  : overdue,
        "rate"     : rate
    }

def start_reminder_scheduler():
    schedule.every(1).minutes.do(check_reminders)

    def run():
        while True:
            schedule.run_pending()
            time.sleep(30)

    thread = threading.Thread(target=run, daemon=True)
    thread.start()
    print("Reminder scheduler started.")

