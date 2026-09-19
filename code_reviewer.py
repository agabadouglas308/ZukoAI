from groq import Groq
import subprocess
import tempfile
import os
import time

# ── CONNECT TO GROQ ──────────────────────────
from config import GROQ_API_KEY
groq_client = Groq(api_key=GROQ_API_KEY)

# ── AI FUNCTION ───────────────────────────────
def ask_ai(prompt, retries=3):
    for attempt in range(retries):
        try:
            response = groq_client.chat.completions.create(
                model="openai/gpt-oss-120b",
                max_tokens=2048,
                timeout=30,
                messages=[
                    {
                        "role": "system",
                        "content": """You are Zuko, a senior
                        software engineer reviewing code for
                        Douglas — a software engineering
                        student in Uganda.
                        You are honest, direct and helpful.
                        You explain issues clearly and simply.
                        You never make the student feel bad
                        for making mistakes — mistakes are
                        how developers learn."""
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
                raise Exception(
                    f"AI request failed: {e}"
                )

# ── DETECT LANGUAGE ───────────────────────────
def detect_language(code):
    language = ask_ai(f"""
    Detect the programming language of this code:
    {code[:500]}
    
    Reply with just the language name.
    Example: Python, JavaScript, Java, PHP, C++
    Nothing else.
    """)
    return language.strip()

# ── EXPLAIN CODE ──────────────────────────────
def explain_code(code, language):
    explanation = ask_ai(f"""
    Explain what this {language} code does
    to Douglas simply:
    
    {code}
    
    Rules:
    - Use simple English
    - Explain what each major part does
    - Mention what the code produces
    - Keep it under 200 words
    - No code in your explanation
    """)
    return explanation

# ── DETECT BUGS ───────────────────────────────
def detect_bugs(code, language):
    bugs = ask_ai(f"""
    Review this {language} code for bugs
    and issues:
    
    {code}
    
    List every bug or issue found.
    Format exactly like this:
    
    BUG 1: description of bug
    LINE: line number if known
    FIX: how to fix it
    
    BUG 2: description of bug
    LINE: line number if known
    FIX: how to fix it
    
    If no bugs found say:
    NO BUGS FOUND: This code looks clean.
    """)
    return bugs

# ── RATE CODE QUALITY ─────────────────────────
def rate_code(code, language):
    rating = ask_ai(f"""
    Rate the quality of this {language} code:
    
    {code}
    
    Rate each category out of 10:
    
    READABILITY: X/10 — reason
    EFFICIENCY: X/10 — reason
    STRUCTURE: X/10 — reason
    BEST PRACTICES: X/10 — reason
    OVERALL: X/10
    
    SUMMARY: one sentence overall feedback
    """)
    return rating

# ── REWRITE CODE ──────────────────────────────
def rewrite_code(code, language):
    rewritten = ask_ai(f"""
    Rewrite this {language} code to be
    cleaner, more efficient and follow
    best practices:
    
    {code}
    
    Rules:
    - Keep the same functionality
    - Improve structure and readability
    - Add helpful comments
    - Follow {language} best practices
    - Return only the improved code
    - No explanation before or after
    """)
    return rewritten

# ── RUN CODE ──────────────────────────────────
def run_code(code, language):
    language = language.lower().strip()

    # Only run Python for safety
    if "python" not in language:
        return (
            f"Running {language} code directly "
            f"is not supported yet.\n"
            f"Only Python code can be run "
            f"inside Zuko right now."
        )

    try:
        # Write code to a temp file
        with tempfile.NamedTemporaryFile(
            mode="w",
            suffix=".py",
            delete=False
        ) as temp_file:
            temp_file.write(code)
            temp_path = temp_file.name

        # Run the temp file
        result = subprocess.run(
            ["python", temp_path],
            capture_output=True,
            text=True,
            timeout=10
        )

        # Clean up temp file
        os.unlink(temp_path)

        # Return output or error
        if result.returncode == 0:
            output = result.stdout
            if not output:
                return "Code ran successfully with no output."
            return f"OUTPUT:\n{output}"
        else:
            error = result.stderr
            return f"ERROR:\n{error}"

    except subprocess.TimeoutExpired:
        return "Code took too long to run. Stopped after 10 seconds."
    except Exception as e:
        return f"Could not run code: {e}"

# ── FULL REVIEW ───────────────────────────────
def full_review(code):
    language = detect_language(code)

    explanation = explain_code(code, language)
    bugs        = detect_bugs(code, language)
    rating      = rate_code(code, language)

    return {
        "language"   : language,
        "explanation": explanation,
        "bugs"       : bugs,
        "rating"     : rating
    }

