from groq import Groq
from instagrapi import Client
import os
import time
from config import (
    GROQ_API_KEY,
    INSTAGRAM_USERNAME,
    INSTAGRAM_PASSWORD
)

groq_client = Groq(api_key=GROQ_API_KEY)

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
                        Threads posts for Douglas — a self
                        taught software engineering student
                        from Tororo Uganda building an AI
                        agent before university.
                        Threads is casual, conversational
                        and engaging. Like Twitter but
                        more personal."""
                    },
                    {"role": "user", "content": prompt}
                ]
            )
            return response.choices[0].message.content
        except Exception as e:  # General exception used due to lack of specific exception documentation for groq_client
            if attempt < retries - 1:
                time.sleep(5)
            else:
                return f"AI unavailable: {e}"

def get_instagram_client():
    client = Client()
    if os.path.exists("instagram_session.json"):
        try:
            client.load_settings("instagram_session.json")
        except Client.LoginRequired as e:
            print(f"Failed to load Instagram session: {e}")
    client.login(INSTAGRAM_USERNAME, INSTAGRAM_PASSWORD)
    client.dump_settings("instagram_session.json")
    return client

def post_to_threads(content):
    try:
        client = get_instagram_client()
        # Threads posting via instagrapi
        client.fbns_publish(
            text=content
        )
        print("Posted to Threads successfully!")
        return True, "Posted successfully"
    except Client.ClientError as e:
        # Fallback — prepare for manual posting
        print(f"Threads post prepared: {content[:50]}...")
        return False, f"Auto post failed: {e}. Copy and post manually."

def generate_threads_post(topic, style="casual"):
    styles = {
        "casual"       : f"Write a casual Threads post about: {topic}. Under 300 chars. Conversational. Add emojis.",
        "tech"         : f"Write a tech Threads post about: {topic}. Developer audience. Under 300 chars. Add emojis.",
        "motivational" : f"Write a motivational Threads post about: {topic}. Under 300 chars. Inspiring. Add emojis.",
        "question"     : f"Write a Threads post as a question about: {topic}. Engage audience. Under 200 chars.",
        "tip"          : f"Write a Threads tip post about: {topic}. One clear tip. Under 300 chars. Add emojis."
    }

    return ask_ai(styles.get(style, styles["casual"]))

def generate_thread_series(topic, num_posts=3):
    posts = []
    for i in range(num_posts):
        post = ask_ai(f"""
        Write post {i+1} of {num_posts} in a Threads series about: {topic}
        Post {i+1} should cover a different angle.
        Under 300 characters.
        Add emojis.
        No quotes around it.
        """)
        posts.append(post)
        time.sleep(1)
    return posts

