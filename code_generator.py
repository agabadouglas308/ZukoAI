from groq import Groq
import subprocess
import tempfile
import os
import sys
import time
import sqlite3
from datetime import datetime
from config import GROQ_API_KEY

groq_client = Groq(api_key=GROQ_API_KEY)

def setup_database():
    conn   = sqlite3.connect("code_gen.db")
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS generated_code (
            id         INTEGER PRIMARY KEY,
            prompt     TEXT,
            language   TEXT,
            code       TEXT,
            ran        INTEGER DEFAULT 0,
            output     TEXT,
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
                max_tokens=2048,
                timeout=30,
                messages=[
                    {
                        "role": "system",
                        "content": """You are Zuko,
                        an expert code generator for
                        Douglas — a software engineering
                        student from Uganda.

                        Rules:
                        - Write clean well commented code
                        - Add print statements so output
                          is visible when code runs
                        - Make it educational and easy
                          to understand
                        - Always include example usage
                        - Return ONLY the code
                        - No markdown backticks
                        - No explanation outside code"""
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ]
            )
            return response.choices[0].message.content
        except Exception as e:
            if attempt < retries - 1:
                time.sleep(5)
            else:
                return f"# AI unavailable: {e}"

def generate_code(prompt, language="Python"):
    lang_instructions = {
        "Python"    : "Generate Python code. Use print() to show all outputs. Add comments explaining each section.",
        "JavaScript": "Generate JavaScript code. Use console.log() for outputs. Include HTML wrapper if needed.",
        "HTML/CSS"  : "Generate complete HTML with embedded CSS. Make it visually appealing. Include all styles inline.",
        "Flask"     : "Generate a complete Flask web app. Include routes and templates as strings. Make it runnable.",
        "SQL"       : "Generate SQL queries. Include sample data inserts. Add comments explaining each query."
    }

    instruction = lang_instructions.get(
        language, lang_instructions["Python"]
    )

    code = ask_ai(f"""
    Generate {language} code for: {prompt}

    Requirements:
    {instruction}

    Make the code complete and runnable.
    Include sample data or examples where needed.
    """)

    # Clean accidental markdown
    code = code.replace(
        "```python", ""
    ).replace(
        "```javascript", ""
    ).replace(
        "```html", ""
    ).replace(
        "```sql", ""
    ).replace(
        "```", ""
    ).strip()

    # Save to database
    conn   = sqlite3.connect("code_gen.db")
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO generated_code
        (prompt, language, code, date_added)
        VALUES (?, ?, ?, ?)
    """, (
        prompt, language, code,
        datetime.now().strftime("%Y-%m-%d %H:%M")
    ))
    conn.commit()
    conn.close()

    return code

def run_python_code(code):
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            suffix=".py",
            delete=False,
            encoding="utf-8"
        ) as f:
            f.write(code)
            temp_file = f.name

        result = subprocess.run(
            [sys.executable, temp_file],
            capture_output=True,
            text=True,
            timeout=15
        )

        output = result.stdout
        errors = result.stderr

        os.unlink(temp_file)

        if errors and not output:
            return False, f"ERROR:\n{errors}"
        elif errors:
            return True, f"OUTPUT:\n{output}\n\nWARNINGS:\n{errors}"
        else:
            return True, output if output \
                else "Code ran successfully with no output."

    except subprocess.TimeoutExpired:
        return False, "Code took too long (15 second limit)."
    except Exception as e:
        return False, f"Failed to run: {e}"

def explain_code(code):
    return ask_ai(f"""
    Explain this code to Douglas simply:

    {code}

    Format:
    WHAT IT DOES: (one sentence)
    HOW IT WORKS: (step by step simple language)
    KEY CONCEPTS: (programming concepts used)

    Under 200 words. Educational tone.
    """)

def improve_code(code, improvement_request):
    improved = ask_ai(f"""
    Improve this code based on this request:
    REQUEST: {improvement_request}

    ORIGINAL CODE:
    {code}

    Return only the improved code.
    No markdown backticks.
    Keep original comments and add new ones.
    """)
    return improved.replace(
        "```python", ""
    ).replace("```", "").strip()

def get_code_history():
    conn   = sqlite3.connect("code_gen.db")
    cursor = conn.cursor()
    cursor.execute("""
        SELECT prompt, language, date_added
        FROM generated_code
        ORDER BY date_added DESC
        LIMIT 10
    """)
    history = cursor.fetchall()
    conn.close()
    return history

