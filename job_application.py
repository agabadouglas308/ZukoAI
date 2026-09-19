# ============================================
# ZUKO JOB APPLICATION WRITER
# Standalone file — writes and sends
# tailored cover letters
# ============================================

from groq import Groq
from email_gmail import send_email
import time

# ── CONNECT TO GROQ ──────────────────────────
from config import GROQ_API_KEY
groq_client = Groq(api_key=GROQ_API_KEY)

# ── YOUR PERSONAL PROFILE ────────────────────
MY_PROFILE = """
Name: Agaba Douglas
Location: Kampala, Uganda
Education: HEAC Program at Busitema University
           Nagongera Campus
           Enrolling Software Engineering
           August 2026
Skills:
- Python (Flask, APIs, automation)
- HTML, CSS, JavaScript
- React and Vite
- Git and GitHub
- AI integration (Groq, Llama3)
- REST APIs
- Deployment (Vercel, Render)
- Database basics (SQLite)
Projects:
- Zuko AI Agent: A live deployed personal AI
  agent built with Python, Flask and Groq AI.
  Features email automation, Instagram posting,
  job application writing and desktop GUI.
  Deployed on Render.com
- Daven Interiors: A React/Vite interior design
  website deployed on Vercel
- Library Management System: Book borrowing and
  fine management system for Busitema University
  with MTN and Airtel Mobile Money integration
Strengths:
- Self taught developer
- Builds and deploys real working products
- Fast learner with strong problem solving
- Passionate about solving African problems
  through technology
"""

# ── AI FUNCTION ───────────────────────────────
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
                        "content": """You are Zuko, a personal
                        AI agent for Douglas — a self taught
                        software engineer from Kampala Uganda.
                        You write powerful tailored job
                        applications. Never write generic
                        cover letters. Every application is
                        specific to the job description."""
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ]
            )
            return response.choices[0].message.content
        except Exception as e:
            print(f"Attempt {attempt + 1} failed: {e}")
            if attempt < retries - 1:
                print("Retrying in 5 seconds...")
                time.sleep(5)
            else:
                raise Exception(
                    "All attempts failed. "
                    "Check internet connection."
                )

# ── ANALYSE JOB FIT ───────────────────────────
def analyse_job(job_description):
    print("Analysing job requirements...")

    analysis = ask_ai(f"""
    Analyse this job description for Douglas.

    JOB DESCRIPTION:
    {job_description}

    DOUGLAS'S PROFILE:
    {MY_PROFILE}

    Reply in exactly this format:
    SCORE: (number 0-100 only)
    MATCHING SKILLS: (comma separated)
    MISSING SKILLS: (comma separated)
    RECOMMENDATION: (one sentence)
    TIP: (one specific thing to highlight)
    """)

    return analysis

# ── WRITE COVER LETTER ────────────────────────
def write_cover_letter(
    job_description,
    company_name,
    role_name
):
    print(
        f"Writing cover letter for "
        f"{role_name} at {company_name}..."
    )

    cover_letter = ask_ai(f"""
    Write a tailored cover letter for this job:

    COMPANY: {company_name}
    ROLE: {role_name}
    JOB DESCRIPTION: {job_description}
    APPLICANT PROFILE: {MY_PROFILE}

    Rules:
    - Start with: Dear Hiring Manager,
    - Paragraph 1: Genuine excitement for
      this specific role and company
    - Paragraph 2: Match applicant skills
      directly to job requirements
    - Paragraph 3: Mention most relevant
      project as proof of ability
    - Paragraph 4: Close professionally
      and request an interview
    - End with: Best regards, Douglas
    - Keep it under 300 words
    - Sound human passionate and confident
    - Never use phrases like
      I am writing to apply
    - No quotes around the letter
    - No explanation before or after
    """)

    return cover_letter

# ── FULL APPLICATION FUNCTION ─────────────────
def apply_for_job(
    job_description,
    company_name,
    role_name,
    hr_email
):
    print("=" * 50)
    print("ZUKO JOB APPLICATION WRITER")
    print("=" * 50)
    print(f"Role    : {role_name}")
    print(f"Company : {company_name}")
    print(f"Email   : {hr_email}")
    print("=" * 50)

    # Step 1: Analyse the job
    print("\nStep 1: Analysing job...")
    analysis = analyse_job(job_description)
    print("\nJob Analysis:")
    print("-" * 40)
    print(analysis)
    print("-" * 40)

    # First confirmation
    proceed = input(
        "\nBased on analysis, proceed? (yes/no): "
    )

    if proceed.lower() != "yes":
        print("Cancelled. Good decision making.")
        return None

    # Step 2: Write cover letter
    print("\nStep 2: Writing cover letter...")
    cover_letter = write_cover_letter(
        job_description,
        company_name,
        role_name
    )

    print("\nZuko wrote this cover letter:")
    print("-" * 40)
    print(cover_letter)
    print("-" * 40)

    # Second confirmation
    confirm = input(
        "\nSend this application? (yes/no): "
    )

    if confirm.lower() == "yes":
        subject = f"Application for {role_name} — Douglas"
        send_email(hr_email, subject, cover_letter)
        print(f"\n✅ Application sent to {company_name}!")
        print("Good luck Douglas. You built real things.")
        return cover_letter
    else:
        print("\nNot sent. Cover letter saved above.")
        return cover_letter


# ── TEST IT STANDALONE ────────────────────────
if __name__ == "__main__":
    sample_job = """
    We are looking for a Junior Web Developer
    to join our team in Kampala Uganda.

    Requirements:
    - Knowledge of HTML CSS and JavaScript
    - Experience with Python or any backend
    - Understanding of APIs
    - Ability to work independently
    - Fresh graduates encouraged to apply

    Responsibilities:
    - Build and maintain web applications
    - Work with REST APIs
    - Write clean documented code

    Send CV to: careers@example.com
    """

    apply_for_job(
        job_description=sample_job,
        company_name="Tech Company Uganda",
        role_name="Junior Web Developer",
        hr_email="youremail@gmail.com"
    )

