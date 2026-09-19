from groq import Groq
from config import GROQ_API_KEY
import time

groq_client = Groq(api_key=GROQ_API_KEY)

MY_PROFILE = """
Name: Douglas
Role: Self-taught Software Engineering Student
Location: Kampala, Uganda
Currently: Building Zuko AI Agent
           Completing HEAC at Busitema University
           Enrolling Software Engineering Aug 2026
Projects: Zuko AI Agent, Daven Interiors,
          Library Management System
Skills: Python, Flask, React, AI Integration,
        Git, GitHub, Vercel, Render
Goal: Software Engineer and AI Developer
      building products for East Africa
"""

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
                        "content": """You are Zuko writing
                        professional LinkedIn content for
                        Douglas — a self taught software
                        engineering student from Uganda
                        building an AI agent before his
                        first university semester.
                        Make posts authentic, inspiring
                        and professional."""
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

def write_project_post(project_name, what_you_built, lessons_learned):
    return ask_ai(f"""
    Write a LinkedIn post about a project Douglas built.

    PROFILE: {MY_PROFILE}
    PROJECT: {project_name}
    WHAT WAS BUILT: {what_you_built}
    LESSONS LEARNED: {lessons_learned}

    Format:
    - Hook line that grabs attention
    - What was built and why
    - Key technical details
    - Lessons learned
    - Call to action or question
    - 3-5 relevant hashtags

    Under 300 words.
    Sound authentic not corporate.
    No quotes around it.
    """)

def write_milestone_post(milestone):
    return ask_ai(f"""
    Write a LinkedIn milestone post for Douglas.

    PROFILE: {MY_PROFILE}
    MILESTONE: {milestone}

    Format:
    - Exciting opening line
    - What the milestone means
    - Journey context
    - What comes next
    - Gratitude note
    - 3-5 hashtags

    Under 250 words.
    Authentic and inspiring.
    No quotes around it.
    """)

def write_learning_post(topic, what_learned):
    return ask_ai(f"""
    Write a LinkedIn learning post for Douglas.

    PROFILE: {MY_PROFILE}
    TOPIC: {topic}
    WHAT WAS LEARNED: {what_learned}

    Format:
    - Interesting hook about the topic
    - Key insight or tip
    - How it applies to real projects
    - Encourage others to learn it
    - 3 hashtags

    Under 200 words.
    Educational and engaging.
    No quotes around it.
    """)

def write_general_post(topic, tone="professional"):
    tones = {
        "professional" : "Professional and insightful",
        "storytelling" : "Story format, personal journey",
        "tips"         : "Tips and lessons format",
        "motivational" : "Motivational and inspiring"
    }
    return ask_ai(f"""
    Write a LinkedIn post for Douglas about: {topic}

    PROFILE: {MY_PROFILE}
    TONE: {tones.get(tone, tones['professional'])}

    Under 250 words.
    Add 3-5 relevant hashtags at the end.
    No quotes around it.
    """)

