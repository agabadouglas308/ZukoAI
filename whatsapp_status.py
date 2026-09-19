from groq import Groq
from config import GROQ_API_KEY
import time
import sqlite3
from datetime import datetime

groq_client = Groq(api_key=GROQ_API_KEY)

def setup_database():
    conn   = sqlite3.connect("whatsapp_statuses.db")
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS statuses (
            id         INTEGER PRIMARY KEY,
            content    TEXT,
            category   TEXT,
            date_added TEXT
        )
    """)
    conn.commit()
    conn.close()

setup_database()

def ask_ai(prompt, retries=3):
    for attempt in range(retries):
        try:
            response = groq_client.chat.completions.create(
                model="openai/gpt-oss-120b",
                max_tokens=512,
                timeout=30,
                messages=[
                    {
                        "role": "system",
                        "content": """You are Zuko writing
                        WhatsApp status content for Douglas
                        — a self taught software engineering
                        student from Tororo Uganda.
                        Make it relatable, short and impactful.
                        WhatsApp statuses are casual and human."""
                    },
                    {"role": "user", "content": prompt}
                ]
            )
            return response.choices[0].message.content
        except Exception as e:
            if attempt < retries - 1:
                time.sleep(5)
            else:
                return f"AI unavailable: {e}"

def generate_status(topic, category="general"):
    prompts = {
        "general"      : f"Write a WhatsApp status about: {topic}. Under 100 words. Casual tone. Add 1-2 emojis.",
        "motivational" : f"Write a motivational WhatsApp status about: {topic}. Under 80 words. Inspiring. Add emojis.",
        "tech"         : f"Write a tech WhatsApp status about: {topic}. Under 100 words. Developer friendly. Add emojis.",
        "personal"     : f"Write a personal WhatsApp status about: {topic}. Under 80 words. Authentic. Add emojis.",
        "funny"        : f"Write a funny WhatsApp status about: {topic}. Under 80 words. Witty and light. Add emojis."
    }

    content = ask_ai(prompts.get(category, prompts["general"]))

    # Save to history
    conn   = sqlite3.connect("whatsapp_statuses.db")
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO statuses (content, category, date_added)
        VALUES (?, ?, ?)
    """, (
        content, category,
        datetime.now().strftime("%Y-%m-%d %H:%M")
    ))
    conn.commit()
    conn.close()

    return content

def get_status_history():
    conn   = sqlite3.connect("whatsapp_statuses.db")
    cursor = conn.cursor()
    cursor.execute("""
        SELECT content, category, date_added
        FROM statuses
        ORDER BY date_added DESC
        LIMIT 10
    """)
    history = cursor.fetchall()
    conn.close()
    return history

def generate_week_of_statuses(theme):
    days    = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
    statuses= []

    for day in days:
        status = ask_ai(f"""
        Write a WhatsApp status for {day} themed around: {theme}
        Make it feel appropriate for {day} of the week.
        Under 80 words. Add emojis.
        No quotes around it.
        """)
        statuses.append({"day": day, "status": status})

    return statuses

