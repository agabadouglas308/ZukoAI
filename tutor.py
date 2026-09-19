from groq import Groq
from email_gmail import send_email
import pdfplumber
import sqlite3
import time

# ── CONNECT TO GROQ ──────────────────────────
from config import GROQ_API_KEY
groq_client = Groq(api_key=GROQ_API_KEY)

# ── YOUR EMAIL ────────────────────────────────
MY_EMAIL = "agabadouglas308@gmail.com"

# ── DATABASE SETUP ────────────────────────────
def setup_database():
    conn = sqlite3.connect("zuko_tutor.db")
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS quiz_scores (
            id          INTEGER PRIMARY KEY,
            pdf_name    TEXT,
            score       INTEGER,
            total       INTEGER,
            percentage  REAL,
            date        TEXT
        )
    """)
    conn.commit()
    conn.close()

setup_database()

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
                        tutor for Douglas — a software
                        engineering student in Uganda.
                        You explain concepts simply and
                        clearly like a patient lecturer.
                        You use examples from everyday
                        Ugandan life when possible.
                        You never make the student feel
                        stupid for not knowing something."""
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
                time.sleep(5)
            else:
                raise Exception("AI request failed.")

# ── READ PDF ──────────────────────────────────
def read_pdf(pdf_path):
    pages = []
    with pdfplumber.open(pdf_path) as pdf:
        for page in pdf.pages:
            text = page.extract_text()
            if text and text.strip():
                pages.append(text.strip())
    return pages

# ── EXPLAIN PAGE ──────────────────────────────
def explain_page(page_text, page_number):
    explanation = ask_ai(f"""
    Explain this content from page {page_number}
    of a study document to Douglas simply:

    {page_text}

    Rules:
    - Use simple English
    - Break it into key points
    - Give one real world example
    - Keep explanation under 200 words
    - End with: "Do you have any questions
      about this page?"
    """)
    return explanation

# ── ANSWER QUESTION ───────────────────────────
def answer_question(question, page_text, page_number):
    answer = ask_ai(f"""
    Douglas is asking a question about
    page {page_number} of his study material.

    PAGE CONTENT:
    {page_text}

    DOUGLAS'S QUESTION:
    {question}

    Answer clearly and simply.
    Use an example if it helps.
    Keep it under 150 words.
    """)
    return answer

# ── GENERATE QUIZ ─────────────────────────────
def generate_quiz(all_pages_text):
    combined = " ".join(all_pages_text[:5])

    quiz = ask_ai(f"""
    Create a mixed quiz for Douglas based on
    this study material:

    {combined[:2000]}

    Generate exactly 5 questions:
    - 3 multiple choice questions
    - 2 open ended questions

    Format exactly like this:

    Q1 (Multiple Choice):
    Question here?
    A) option one
    B) option two
    C) option three
    D) option four
    Answer: B

    Q2 (Multiple Choice):
    Question here?
    A) option one
    B) option two
    C) option three
    D) option four
    Answer: A

    Q3 (Multiple Choice):
    Question here?
    A) option one
    B) option two
    C) option three
    D) option four
    Answer: C

    Q4 (Open Ended):
    Question here?
    Model Answer: A clear answer here

    Q5 (Open Ended):
    Question here?
    Model Answer: A clear answer here
    """)
    return quiz

# ── MARK QUIZ ─────────────────────────────────
def mark_quiz(quiz_text, answers):
    marking = ask_ai(f"""
    Mark these quiz answers for Douglas.

    QUIZ:
    {quiz_text}

    DOUGLAS'S ANSWERS:
    {answers}

    For each question:
    - State if correct or wrong
    - Give the right answer if wrong
    - Give encouragement

    At the end give:
    SCORE: X out of 5
    PERCENTAGE: X%
    FEEDBACK: one encouraging sentence
    """)
    return marking

# ── SAVE SCORE ────────────────────────────────
def save_score(pdf_name, score, total):
    from datetime import datetime
    percentage = (score / total) * 100
    conn   = sqlite3.connect("zuko_tutor.db")
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO quiz_scores
        (pdf_name, score, total, percentage, date)
        VALUES (?, ?, ?, ?, ?)
    """, (
        pdf_name,
        score,
        total,
        percentage,
        datetime.now().strftime("%Y-%m-%d %H:%M")
    ))
    conn.commit()
    conn.close()
    print(f"Score saved: {score}/{total} ({percentage:.1f}%)")

# ── SEND RESULTS BY EMAIL ─────────────────────
def send_results(pdf_name, marking_result, score, total):
    percentage = (score / total) * 100
    subject    = f"Zuko Tutor — Quiz Results for {pdf_name}"
    body       = f"""
Hi Douglas,

Here are your quiz results for: {pdf_name}

SCORE: {score} out of {total} ({percentage:.1f}%)

DETAILED RESULTS:
{marking_result}

Keep studying Douglas.
Every quiz brings you closer to mastery.

Your AI Tutor,
Zuko 🤖
    """
    send_email(MY_EMAIL, subject, body)
    print("Results sent to your email!")

# ── GET SCORE FROM MARKING ────────────────────
def extract_score(marking_text):
    try:
        for line in marking_text.split("\n"):
            if "SCORE:" in line:
                parts = line.replace(
                    "SCORE:", ""
                ).strip()
                score = int(
                    parts.split("out")[0].strip()
                )
                return score
    except Exception:
        pass
    return 3

