from groq import Groq
import sqlite3
from datetime import datetime
from config import GROQ_API_KEY

groq_client = Groq(api_key=GROQ_API_KEY)

def setup_database():
    conn   = sqlite3.connect("adaptive.db")
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS topic_scores (
            id         INTEGER PRIMARY KEY,
            topic      TEXT,
            correct    INTEGER DEFAULT 0,
            wrong      INTEGER DEFAULT 0,
            last_score REAL DEFAULT 0,
            last_study TEXT,
            sessions   INTEGER DEFAULT 0
        )
    """)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS study_history (
            id        INTEGER PRIMARY KEY,
            topic     TEXT,
            score     INTEGER,
            total     INTEGER,
            date      TEXT
        )
    """)
    conn.commit()
    conn.close()

setup_database()

def ask_ai(prompt):
    try:
        response = groq_client.chat.completions.create(
            model="openai/gpt-oss-120b",
            max_tokens=1024,
            timeout=30,
            messages=[
                {
                    "role": "system",
                    "content": """You are Zuko, an adaptive
                    learning tutor for Douglas — a software
                    engineering student in Uganda.
                    You adapt your teaching based on
                    Douglas's weak topics and performance."""
                },
                {"role": "user", "content": prompt}
            ]
        )
        return response.choices[0].message.content
    except ValueError as val_err:
        print(f"Value error: {val_err}")
    except KeyError as key_err:
        print(f"Key error: {key_err}")
    except RuntimeError as runtime_err:
        print(f"Runtime error: {runtime_err}")

def update_topic_score(topic, correct, wrong):
    if not topic:
        raise ValueError("Topic cannot be empty.")
    if correct < 0 or wrong < 0:
        raise ValueError("Correct and wrong values must be non-negative.")

    total = correct + wrong
    score = (correct / total * 100) if total > 0 else 0
    try:
        conn = sqlite3.connect("adaptive.db")
        cursor = conn.cursor()

        cursor.execute(
            "SELECT id FROM topic_scores WHERE topic=?",
            (topic,)
        )
        existing = cursor.fetchone()

        if existing:
            cursor.execute(
                """
                UPDATE topic_scores
                SET correct = correct + ?,
                    wrong = wrong + ?,
                    last_score = ?,
                    last_study = ?,
                    sessions = sessions + 1
                WHERE topic = ?
                """,
                (
                    correct, wrong, score,
                    datetime.now().strftime("%Y-%m-%d"),
                    topic
                )
            )
        else:
            cursor.execute(
                """
                INSERT INTO topic_scores
                (topic, correct, wrong,
                 last_score, last_study, sessions)
                VALUES (?, ?, ?, ?, ?, 1)
                """,
                (
                    topic, correct, wrong,
                    score,
                    datetime.now().strftime("%Y-%m-%d")
                )
            )

        cursor.execute(
            """
            INSERT INTO study_history
            (topic, score, total, date)
            VALUES (?, ?, ?, ?)
            """,
            (
                topic, correct, total,
                datetime.now().strftime("%Y-%m-%d %H:%M")
            )
        )
        conn.commit()
    except sqlite3.DatabaseError as db_err:
        print(f"Database error: {db_err}")
    finally:
        conn.close()

def get_weak_topics(threshold=70):
    conn   = sqlite3.connect("adaptive.db")
    cursor = conn.cursor()
    cursor.execute("""
        SELECT topic, last_score, correct,
               wrong, sessions
        FROM topic_scores
        WHERE last_score < ?
        ORDER BY last_score ASC
        LIMIT 5
    """, (threshold,))
    weak = cursor.fetchall()
    conn.close()
    return weak

def get_all_topics():
    conn   = sqlite3.connect("adaptive.db")
    cursor = conn.cursor()
    cursor.execute("""
        SELECT topic, last_score, correct,
               wrong, sessions, last_study
        FROM topic_scores
        ORDER BY last_score ASC
    """)
    topics = cursor.fetchall()
    conn.close()
    return topics

def generate_adaptive_quiz(topic=None):
    weak = get_weak_topics()

    if not topic:
        if weak:
            topic = weak[0][0]
            focus = f"Focus heavily on this since score is {weak[0][1]:.0f}%"
        else:
            topic = "Python programming fundamentals"
            focus = "Comprehensive review"
    else:
        focus = "Topic requested by Douglas"

    quiz = ask_ai(f"""
    Generate 5 adaptive quiz questions about: {topic}
    Context: {focus}

    For weak topics use more basic questions first.
    For strong topics use advanced questions.

    Format:
    Q1: Question?
    ANSWER: Answer here

    Q2: Question?
    ANSWER: Answer here

    Q3: Question?
    ANSWER: Answer here

    Q4: Question?
    ANSWER: Answer here

    Q5: Question?
    ANSWER: Answer here
    """)

    return topic, quiz

def get_learning_recommendations():
    weak   = get_weak_topics()
    topics = get_all_topics()

    if not topics:
        return "No study history yet. Start studying to get recommendations."

    recommendations = ask_ai(f"""
    Give Douglas personalised study recommendations.

    His weak topics:
    {[f"{t[0]}: {t[1]:.0f}%" for t in weak]}

    All his topics:
    {[f"{t[0]}: {t[1]:.0f}%" for t in topics]}

    Provide:
    1. Top 3 topics to study today
    2. Why each is important
    3. How long to spend on each
    4. One encouraging note

    Under 200 words. Be specific.
    """)

    return recommendations

def get_progress_summary():
    topics = get_all_topics()
    if not topics:
        return {
            "total_topics"  : 0,
            "mastered"      : 0,
            "needs_work"    : 0,
            "average_score" : 0
        }

    mastered   = sum(1 for t in topics if t[1] >= 80)
    needs_work = sum(1 for t in topics if t[1] < 70)
    avg_score  = sum(t[1] for t in topics) / len(topics)

    return {
        "total_topics" : len(topics),
        "mastered"     : mastered,
        "needs_work"   : needs_work,
        "average_score": avg_score
    }

