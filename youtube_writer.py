from groq import Groq
from config import GROQ_API_KEY
import time
import sqlite3
from datetime import datetime

groq_client = Groq(api_key=GROQ_API_KEY)

MY_CHANNEL = """
Channel: Douglas Tech Uganda
Niche: Software engineering, AI, coding tutorials
Target: Ugandan and East African tech enthusiasts
Style: Educational but casual and relatable
Goal: Help young Africans learn software development
"""

def setup_database():
    conn   = sqlite3.connect("youtube_videos.db")
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS videos (
            id          INTEGER PRIMARY KEY,
            title       TEXT,
            description TEXT,
            tags        TEXT,
            video_type  TEXT,
            date_added  TEXT
        )
    """)
    conn.commit()
    conn.close()

setup_database()

# Remove invalid Groq.exceptions reference and refine exception handling

def ask_ai(prompt, retries=3):
    for attempt in range(retries):
        try:
            response = groq_client.chat.completions.create(
                model="openai/gpt-oss-120b",
                max_tokens=1024,
                timeout=30,
                messages=[
                    {
                        "role": "system",
                        "content": f"""You are Zuko helping
                        Douglas create YouTube content.
                        Channel info: {MY_CHANNEL}
                        Write compelling, SEO-friendly content
                        that attracts African tech audience."""
                    },
                    {"role": "user", "content": prompt}
                ]
            )
            return response.choices[0].message.content
        except Exception as e:
            if attempt < retries - 1:
                time.sleep(5)
            else:
                return f"Unexpected error: {e}"

def generate_video_package(topic, video_type="tutorial"):
    types = {
        "tutorial"  : "step by step coding tutorial",
        "shorts"    : "60 second YouTube Shorts video",
        "vlog"      : "developer vlog / day in life",
        "review"    : "tech review or comparison",
        "tips"      : "quick tips video"
    }

    video_desc = types.get(video_type, types["tutorial"])

    title = ask_ai(f"""
    Write 5 YouTube title options for a {video_desc} about: {topic}

    Rules:
    - Each title under 70 characters
    - SEO friendly
    - Compelling and clickable
    - Relevant to African tech audience
    - Number them 1-5

    Just the titles, no explanation.
    """)

    description = ask_ai(f"""
    Write a YouTube video description for a {video_desc} about: {topic}

    Include:
    - Hook (first 2 lines are crucial)
    - What viewers will learn
    - Timestamps placeholder (00:00, 02:00 etc)
    - Call to action (like, subscribe, comment)
    - Relevant links placeholder
    - About channel section
    - 3-5 relevant hashtags at bottom

    Under 400 words. SEO friendly.
    """)

    tags = ask_ai(f"""
    Generate 20 YouTube tags for a {video_desc} about: {topic}

    Mix of:
    - Broad tags (python, coding)
    - Specific tags (python tutorial uganda)
    - Long tail tags (learn python in africa)
    - Channel tags (douglas tech uganda)

    Return as comma separated list.
    No explanation, just the tags.
    """)

    # Ensure title is not None before splitting
    first_title = title.split('\n')[0] if title else "Untitled Video"

    # Save to database
    conn   = sqlite3.connect("youtube_videos.db")
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO videos
        (title, description, tags, video_type, date_added)
        VALUES (?, ?, ?, ?, ?)
    """, (
        first_title,
        description, tags, video_type,
        datetime.now().strftime("%Y-%m-%d")
    ))
    conn.commit()
    conn.close()

    return {
        "titles"     : title,
        "description": description,
        "tags"       : tags
    }

def generate_shorts_script(topic, duration_seconds=60):
    return ask_ai(f"""
    Write a {duration_seconds} second YouTube Shorts script
    for Douglas about: {topic}

    Format:
    HOOK (0-3 seconds): Grab attention immediately
    MAIN POINT 1 (3-20 seconds): First key point
    MAIN POINT 2 (20-40 seconds): Second key point
    CALL TO ACTION (40-60 seconds): Follow for more

    Make it energetic and fast-paced.
    Written for a Ugandan tech creator.
    Under 150 words total.
    """)

def get_video_history():
    conn   = sqlite3.connect("youtube_videos.db")
    cursor = conn.cursor()
    cursor.execute("""
        SELECT title, video_type, date_added
        FROM videos
        ORDER BY date_added DESC
        LIMIT 10
    """)
    history = cursor.fetchall()
    conn.close()
    return history

