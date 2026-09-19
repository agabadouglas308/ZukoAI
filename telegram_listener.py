import requests
import time
from config import TELEGRAM_TOKEN, TELEGRAM_CHAT_ID
from command_centre import process_command

TELEGRAM_API = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}"
last_update_id = 0


def clear_webhook():
    try:
        r = requests.get(f"{TELEGRAM_API}/deleteWebhook", timeout=5)
        print(f"Webhook cleared: {r.json()}")
    except Exception as e:
        print(f"Could not clear webhook: {e}")


def get_updates():
    global last_update_id
    url = f"{TELEGRAM_API}/getUpdates?timeout=30&offset={last_update_id + 1}"
    try:
        response = requests.get(url, timeout=35)
        data = response.json()
        if data.get("ok"):
            for update in data["result"]:
                last_update_id = update["update_id"]
                handle_update(update)
    except Exception as e:
        print(f"Polling error: {e}")


def handle_update(update):
    message = update.get("message")
    if not message:
        return
    chat_id = message["chat"]["id"]
    text = message.get("text", "").strip()
    if chat_id != int(TELEGRAM_CHAT_ID):
        return
    if not text:
        return
    try:
        result = process_command(text, callback=None)
    except Exception as e:
        result = f"Error: {e}"
    if not result or not str(result).strip():
        result = "I received your message but couldn't process it."
    send_message(chat_id, result)


def send_message(chat_id, text):
    url = f"{TELEGRAM_API}/sendMessage"
    payload = {"chat_id": chat_id, "text": str(text)[:4000]}
    try:
        requests.post(url, json=payload, timeout=5)
    except Exception as e:
        print(f"Send error: {e}")


def start_telegram_listener():
    clear_webhook()
    print("Telegram listener started. Waiting for messages...")
    while True:
        get_updates()
        time.sleep(1)


if __name__ == "__main__":
    start_telegram_listener()