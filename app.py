from flask import Flask, render_template, request
from groq import Groq
from email_gmail import send_email
app = Flask(__name__)

# ── CONNECT TO GROQ ──────────────────────────
import os
from config import GROQ_API_KEY
groq_client = Groq(api_key=GROQ_API_KEY)


# ── AI WRITING FUNCTION ──────────────────────
def ask_ai(prompt):
    response = groq_client.chat.completions.create(
        model="openai/gpt-oss-120b",
        max_tokens=1024,
        messages=[
            {"role": "user", "content": prompt}
        ]
    )
    return response.choices[0].message.content


# --- HOMEPAGE ROUTE AND FORM HANDLER ---
@app.route("/", methods=["GET", "POST"])
def home():
    if request.method == "POST":
        action = request.form.get("action")
        if action == "send_email":
            to = request.form.get("email_to")
            subject = request.form.get("email_subject")
            body = request.form.get("email_body")
            # AI writes the email body if not provided
            if not body:
                body = ask_ai(f"""
                    Write a professional email about: {subject}
                    Rules:
                    - Keep it under 500 words
                    - Make it polite and professional
                    - Do not add a subject line
                    - Do not add quotes around it
                """)
            # Actually send the email
            try:
                send_email(to, subject, body)
                result = "Email sent successfully!"
            except Exception as e:
                result = f"Failed to send email: {e}"
            return render_template("result.html", result=result)
        elif action == "post_insta":
            topic = request.form.get("insta_topic")
            mood = request.form.get("insta_mood")
            # AI writes the caption
            caption = ask_ai(f"""
                Write an Instagram caption about: {topic}
                Mood: {mood}
                Rules:
                - Make it personal and authentic
                - Keep it under 50 words
                - Add 5 relevant hashtags at the end
                - Do not add quotes around it
                - Write it as if a young Ugandan person is posting
            """)
            # (Optional: handle image upload and posting to Instagram here)
            return render_template("result.html", result=caption)
    return render_template("index.html")

# ── RUN THE APP ──────────────────────────────
if __name__ == "__main__":
    app.run(debug=True)

