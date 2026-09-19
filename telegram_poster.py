import requests
from config import GROQ_API_KEY

class MockGroq:
    def __init__(self, api_key):
        self.api_key = api_key

    class chat:
        class completions:
            @staticmethod
            def create(messages):
                user_message = messages[0]["content"] if messages else ""
                return type("Response", (object,), {
                    "choices": [
                        type("Choice", (object,), {
                            "message": type("Message", (object,), {"content": f"Mock response to: {user_message}"})
                        })
                    ]
                })

groq_client = MockGroq(api_key=GROQ_API_KEY)

TELEGRAM_TOKEN  = "your-telegram-bot-token"
TELEGRAM_CHAT_ID= "your-channel-chat-id"

def ask_ai(prompt):
    try:
        response = MockGroq.chat.completions.create(
            messages=[{"role": "user", "content": prompt}]
        )
        return response.choices[0].message.content
    except KeyError as e:
        return f"AI response error: {e}"
    except AttributeError as e:
        return f"AI attribute error: {e}"

def post_to_telegram(message):
    try:
        url     = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
        payload = {
            "chat_id"   : TELEGRAM_CHAT_ID,
            "text"      : message,
            "parse_mode": "Markdown"
        }
        response = requests.post(url, json=payload, timeout=10)
        if response.status_code == 200:
            print("Posted to Telegram successfully!")
            return True
        else:
            print(f"Telegram failed: {response.text}")
            return False
    except requests.RequestException as e:
        print(f"Telegram request error: {e}")
        return False

def generate_and_post(topic, post_type="general"):
    prompts = {
        "tech"    : f"""Write a Telegram post about: {topic}
                   Tech focused, educational tone.
                   Add relevant emojis.
                   Under 200 words.
                   No quotes around it.""",
        "coding"  : f"""Write a coding tip post about: {topic}
                   Include a brief code example if relevant.
                   Educational and practical.
                   Under 200 words.""",
        "general" : f"""Write a Telegram channel post about: {topic}
                   Engaging and informative.
                   Add relevant emojis.
                   Under 200 words.
                   Written for Ugandan tech audience."""
    }

    content = ask_ai(prompts.get(post_type, prompts["general"]))
    success = post_to_telegram(content)
    return content, success

def send_custom_post(message):
    return post_to_telegram(message)

