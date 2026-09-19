from groq import Groq
from email_gmail import send_email
import os
#connect to groq
from config import GROQ_API_KEY
groq_client = Groq(api_key=GROQ_API_KEY)


def generate_email(topic, tone="professional"):
    print("Zuko 1.0 is writing your email...")
    email_body = groq_client.chat.completions.create(
         model="openai/gpt-oss-120b",
        max_tokens=1024,
        messages=[
            {"role": "system",
              "content": """You are Zuko 1.0, a personal AI agent for Douglas - a software engineering student in uganda. write a clear, professional emails that sound human authentic."""
            },
            {"role": "user", 
             "content": f"""Write an email about: {topic}
Tone: {tone}
Rules:
- Do not include a subject line
- Do not add quotes around it
- Start direcrly with Dear or Hello and end with a signature like "Best regards, Douglas" or "Sincerely, Douglas"
- Keep it under 150 words
                """}

        ]
    )

    return email_body.choices[0].message.content
def generate_and_send(to_address, subject, topic, tone="professional"):

    print("=" * 50)
    print("Zuko email agent")
    print("=" * 50)

    body = generate_email(topic, tone)
    print("\nZuko wrote this email:")
    print("-" * 40)
    print(body)
    print("-" * 40)
    # sending using Gmail API
    

    print("\nSending via Gmail API...")
    send_email(to_address, subject, body)
    print("Email generated and sent successfully!")

    # Return body so GUI can display it
    return body
