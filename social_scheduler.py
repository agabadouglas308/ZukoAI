from groq import Groq
import sqlite3
import schedule
import threading
import time
from datetime import datetime
from instagrapi import Client
from requests.exceptions import RequestException
from pathlib import Path
import os
from config import (
    GROQ_API_KEY,
    INSTAGRAM_USERNAME,
    INSTAGRAM_PASSWORD
)

groq_client = Groq(api_key=GROQ_API_KEY)

def setup_database():
    conn   = sqlite3.connect("scheduled_posts.db")
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS scheduled_posts (
            id          INTEGER PRIMARY KEY,
            platform    TEXT,
            content     TEXT,
            image_path  TEXT,
            schedule_time TEXT,
            schedule_date TEXT,
            status      TEXT DEFAULT 'pending',
            date_added  TEXT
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
            messages=[{"role": "user", "content": prompt}]
        )
        return response.choices[0].message.content
    except RequestException as api_err:
        return f"AI unavailable: {api_err}"

def add_scheduled_post(
    platform, content, schedule_date,
    schedule_time, image_path=None
):
    conn   = sqlite3.connect("scheduled_posts.db")
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO scheduled_posts
        (platform, content, image_path,
         schedule_time, schedule_date, date_added)
        VALUES (?, ?, ?, ?, ?, ?)
    """, (
        platform, content, image_path,
        schedule_time, schedule_date,
        datetime.now().strftime("%Y-%m-%d %H:%M")
    ))
    conn.commit()
    conn.close()

def get_scheduled_posts(status="pending"):
    conn   = sqlite3.connect("scheduled_posts.db")
    cursor = conn.cursor()
    cursor.execute("""
        SELECT * FROM scheduled_posts
        WHERE status = ?
        ORDER BY schedule_date, schedule_time ASC
    """, (status,))
    posts = cursor.fetchall()
    conn.close()
    return posts

def delete_scheduled_post(post_id):
    conn   = sqlite3.connect("scheduled_posts.db")
    cursor = conn.cursor()
    cursor.execute(
        "UPDATE scheduled_posts SET status = 'deleted' WHERE id = ?",
        (post_id,)
    )
    conn.commit()
    conn.close()

def mark_posted(post_id):
    conn   = sqlite3.connect("scheduled_posts.db")
    cursor = conn.cursor()
    cursor.execute(
        "UPDATE scheduled_posts SET status = 'posted' WHERE id = ?",
        (post_id,)
    )
    conn.commit()
    conn.close()

def post_to_instagram(content, image_path=None):
    try:
        instagram = Client()
        if os.path.exists("instagram_session.json"):
            instagram.load_settings("instagram_session.json")
        instagram.login(INSTAGRAM_USERNAME, INSTAGRAM_PASSWORD)
        if image_path and os.path.exists(image_path):
            instagram.photo_upload(
                path=Path(image_path), caption=content
            )
            return True
        return False
    except RequestException as api_err:
        print(f"Instagram API error: {api_err}")
        return False
    except OSError as file_err:
        print(f"File error: {file_err}")
        return False

def generate_post_content(topic, platform, mood="motivational"):
    prompts = {
        "Instagram": f"""
            Write an Instagram caption about: {topic}
            Mood: {mood}
            Add 5 hashtags at the end.
            Under 150 words.
            Written as a young Ugandan developer.
            No quotes around it.
        """,
        "Telegram": f"""
            Write a Telegram channel post about: {topic}
            Mood: {mood}
            Keep it under 200 words.
            Professional but friendly tone.
        """,
        "LinkedIn": f"""
            Write a LinkedIn post about: {topic}
            Professional tone.
            Under 200 words.
            Add 3 relevant hashtags.
        """
    }
    return ask_ai(prompts.get(platform, prompts["Instagram"]))

def check_and_post(callback=None):
    posts = get_scheduled_posts()
    now   = datetime.now()

    for post in posts:
        p_id     = post[0]
        platform = post[1]
        content  = post[2]
        image    = post[3]
        p_time   = post[4]
        p_date   = post[5]

        scheduled = datetime.strptime(
            f"{p_date} {p_time}", "%Y-%m-%d %H:%M"
        )

        if now >= scheduled:
            success = False
            if platform == "Instagram":
                success = post_to_instagram(content, image)

            if success:
                mark_posted(p_id)
                msg = f"✅ Posted to {platform}: {content[:50]}..."
            else:
                msg = f"❌ Failed to post to {platform}"

            print(msg)
            if callback:
                callback(msg)

def start_scheduler(callback=None):
    schedule.every(1).minutes.do(
        check_and_post, callback=callback
    )

    def run():
        while True:
            schedule.run_pending()
            time.sleep(30)

    thread = threading.Thread(target=run, daemon=True)
    thread.start()
    print("Social media scheduler started.")

