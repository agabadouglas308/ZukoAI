from groq import Groq
import sqlite3
from datetime import datetime
from config import GROQ_API_KEY

groq_client = Groq(api_key=GROQ_API_KEY)

def setup_database():
    conn   = sqlite3.connect("progress.db")
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS skills (
            id         INTEGER PRIMARY KEY,
            skill      TEXT,
            level      TEXT,
            date_added TEXT
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS projects (
            id          INTEGER PRIMARY KEY,
            name        TEXT,
            description TEXT,
            tech_stack  TEXT,
            status      TEXT,
            url         TEXT,
            date_added  TEXT
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS goals (
            id          INTEGER PRIMARY KEY,
            goal        TEXT,
            deadline    TEXT,
            status      TEXT DEFAULT 'active',
            date_added  TEXT
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS learning_log (
            id         INTEGER PRIMARY KEY,
            topic      TEXT,
            source     TEXT,
            notes      TEXT,
            date_added TEXT
        )
    """)

    conn.commit()
    conn.close()

setup_database()

def ask_ai(prompt):
    try:
        response = groq_client.chat.completions.create(
            model="openai/gpt-oss-120b",
            max_tokens=512,
            timeout=30,
            messages=[
                {
                    "role": "system",
                    "content": """You are Zuko helping
                    Douglas track and reflect on his
                    learning journey as a self taught
                    software engineering student from
                    Tororo Uganda."""
                },
                {"role": "user", "content": prompt}
            ]
        )
        return response.choices[0].message.content
    except Exception as e:
        return f"AI unavailable: {e}"

# ── SKILLS ────────────────────────────────────
def add_skill(skill, level="Beginner"):
    conn   = sqlite3.connect("progress.db")
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO skills (skill, level, date_added)
        VALUES (?, ?, ?)
    """, (skill, level, datetime.now().strftime("%Y-%m-%d")))
    conn.commit()
    conn.close()

def get_skills():
    conn   = sqlite3.connect("progress.db")
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM skills ORDER BY level, skill")
    skills = cursor.fetchall()
    conn.close()
    return skills

def update_skill_level(skill_id, new_level):
    conn   = sqlite3.connect("progress.db")
    cursor = conn.cursor()
    cursor.execute(
        "UPDATE skills SET level=? WHERE id=?",
        (new_level, skill_id)
    )
    conn.commit()
    conn.close()

# ── PROJECTS ──────────────────────────────────
def add_project(name, description, tech_stack, status="In Progress", url=""):
    conn   = sqlite3.connect("progress.db")
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO projects
        (name, description, tech_stack, status, url, date_added)
        VALUES (?, ?, ?, ?, ?, ?)
    """, (
        name, description, tech_stack,
        status, url,
        datetime.now().strftime("%Y-%m-%d")
    ))
    conn.commit()
    conn.close()

def get_projects():
    conn   = sqlite3.connect("progress.db")
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM projects ORDER BY date_added DESC")
    projects = cursor.fetchall()
    conn.close()
    return projects

# ── GOALS ─────────────────────────────────────
def add_goal(goal, deadline):
    conn   = sqlite3.connect("progress.db")
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO goals (goal, deadline, date_added)
        VALUES (?, ?, ?)
    """, (goal, deadline, datetime.now().strftime("%Y-%m-%d")))
    conn.commit()
    conn.close()

def get_goals(status=None):
    conn   = sqlite3.connect("progress.db")
    cursor = conn.cursor()
    if status:
        cursor.execute(
            "SELECT * FROM goals WHERE status=? ORDER BY deadline",
            (status,)
        )
    else:
        cursor.execute("SELECT * FROM goals ORDER BY deadline")
    goals = cursor.fetchall()
    conn.close()
    return goals

def complete_goal(goal_id):
    conn   = sqlite3.connect("progress.db")
    cursor = conn.cursor()
    cursor.execute(
        "UPDATE goals SET status='completed' WHERE id=?",
        (goal_id,)
    )
    conn.commit()
    conn.close()

# ── LEARNING LOG ──────────────────────────────
def add_learning(topic, source, notes):
    conn   = sqlite3.connect("progress.db")
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO learning_log
        (topic, source, notes, date_added)
        VALUES (?, ?, ?, ?)
    """, (
        topic, source, notes,
        datetime.now().strftime("%Y-%m-%d %H:%M")
    ))
    conn.commit()
    conn.close()

def get_learning_log():
    conn   = sqlite3.connect("progress.db")
    cursor = conn.cursor()
    cursor.execute("""
        SELECT * FROM learning_log
        ORDER BY date_added DESC LIMIT 20
    """)
    log = cursor.fetchall()
    conn.close()
    return log

# ── AI PORTFOLIO GENERATOR ────────────────────
def generate_portfolio_summary():
    skills   = get_skills()
    projects = get_projects()
    goals    = get_goals(status="active")

    skills_text   = "\n".join([f"→ {s[1]} ({s[2]})" for s in skills])
    projects_text = "\n".join([f"→ {p[1]}: {p[3]}" for p in projects])
    goals_text    = "\n".join([f"→ {g[1]} by {g[2]}" for g in goals])

    return ask_ai(f"""
    Write a professional portfolio summary for Douglas.

    SKILLS:
    {skills_text}

    PROJECTS:
    {projects_text}

    GOALS:
    {goals_text}

    Write it as:
    1. Professional bio (2 sentences)
    2. Key skills summary
    3. Notable projects
    4. Career direction

    Under 250 words. Professional tone.
    Suitable for LinkedIn or CV.
    """)

# ── PROGRESS STATS ────────────────────────────
def get_progress_stats():
    conn   = sqlite3.connect("progress.db")
    cursor = conn.cursor()

    cursor.execute("SELECT COUNT(*) FROM skills")
    total_skills = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM skills WHERE level='Advanced'")
    advanced = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM projects")
    total_projects = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM projects WHERE status='Completed'")
    completed_projects = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM goals WHERE status='active'")
    active_goals = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM goals WHERE status='completed'")
    completed_goals = cursor.fetchone()[0]

    conn.close()
    return {
        "total_skills"      : total_skills,
        "advanced_skills"   : advanced,
        "total_projects"    : total_projects,
        "completed_projects": completed_projects,
        "active_goals"      : active_goals,
        "completed_goals"   : completed_goals
    }

