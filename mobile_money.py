from groq import Groq
import sqlite3
import base64
from email_gmail import get_gmail_service
from config import GROQ_API_KEY
import time
import json
import binascii

groq_client = Groq(api_key=GROQ_API_KEY)

def setup_database():
    conn   = sqlite3.connect("mobile_money.db")
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS transactions (
            id          INTEGER PRIMARY KEY,
            type        TEXT,
            amount      REAL,
            sender      TEXT,
            recipient   TEXT,
            balance     REAL,
            timestamp   TEXT,
            raw_message TEXT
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
                max_tokens=300,
                timeout=30,
                messages=[
                    {
                        "role": "system",
                        "content": """Extract mobile money
                    transaction details from SMS messages.
                    Return structured data only."""
                    },
                    {"role": "user", "content": prompt}
                ]
            )
            return response.choices[0].message.content
        except (ConnectionError, TimeoutError) as e:
            print(f"Network error in ask_ai: {e}")
            if attempt < retries - 1:
                time.sleep(5)
            else:
                return ""
        except KeyError as key_err:
            print(f"Key error in ask_ai: {key_err}")
            return ""
        except ValueError as val_err:
            print(f"Value error in ask_ai: {val_err}")
            return ""

def get_mobile_money_emails():
    try:
        service = get_gmail_service()
        if not service or not hasattr(service, 'users'):
            raise AttributeError("Gmail service object is invalid or missing 'users' attribute.")

        results = service.users().messages().list(
            userId="me",
            q="from:MTN OR from:Airtel mobile money",
            maxResults=20
        ).execute()

        messages = results.get("messages", [])
        if not messages:
            print("No messages found.")
            return []

        emails = []

        for msg in messages:
            try:
                message_id = msg.get("id")
                if not message_id:
                    print("Message ID is missing.")
                    continue

                if not hasattr(service, 'users'):
                    raise AttributeError("The Gmail service object is missing the 'users' attribute.")

                message = service.users().messages().get(
                    userId="me", id=message_id
                ).execute()

                body = ""
                if "parts" in message["payload"]:
                    for part in message["payload"]["parts"]:
                        if part["mimeType"] == "text/plain":
                            data = part["body"].get("data", "")
                            if data:
                                try:
                                    body = base64.urlsafe_b64decode(
                                        data
                                    ).decode("utf-8", errors="ignore")
                                    break
                                except (binascii.Error, UnicodeDecodeError) as decode_error:
                                    print(f"Error decoding message body: {decode_error}")
                elif "body" in message["payload"]:
                    body = message["payload"]["body"].get("data", "")

                emails.append(body)

            except KeyError as key_err:
                print(f"Key error processing message: {key_err}")
            except (ConnectionError, TimeoutError) as net_err:
                print(f"Network error processing message: {net_err}")
            except AttributeError as attr_err:
                print(f"Service Error: {attr_err}")
            except Exception as e:
                print(f"Unexpected error processing message: {e}")

        return emails

    except AttributeError as attr_err:
        print(f"Service Error: {attr_err}")
        return []
    except (ConnectionError, TimeoutError) as net_err:
        print(f"Network error: {net_err}")
        return []
    except Exception as e:
        print(f"Unexpected error: {e}")
        return []

def parse_transaction(sms_text):
    try:
        result = ask_ai(f"""
        Extract transaction details from this SMS:
        {sms_text}

        Rules:
        - Include sender, amount, date, and reference number.
        - Format as JSON.
        """)
        if not result:
            raise ValueError("AI response is empty.")

        transaction_details = json.loads(result)
        return transaction_details

    except json.JSONDecodeError as json_error:
        print(f"JSON decode error in parse_transaction: {json_error}")
        return {}
    except ValueError as value_error:
        print(f"Value error in parse_transaction: {value_error}")
        return {}
    except Exception as e:
        print(f"Unexpected error in parse_transaction: {e}")
        return {}

def save_transaction(transaction):
    conn   = sqlite3.connect("mobile_money.db")
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO transactions
        (type, amount, sender, recipient,
         balance, timestamp, raw_message)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """, (
        transaction.get("type", "unknown"),
        transaction.get("amount", 0),
        transaction.get("sender", ""),
        transaction.get("recipient", ""),
        transaction.get("balance", 0),
        transaction.get("timestamp", ""),
        transaction.get("raw_message", "")
    ))
    conn.commit()
    conn.close()

def sync_transactions():
    emails   = get_mobile_money_emails()
    new_count = 0

    for email in emails:
        transaction = parse_transaction(email)
        if transaction and transaction.get("amount", 0) > 0:
            save_transaction(transaction)
            new_count += 1

    return new_count

def get_transactions(limit=20):
    conn   = sqlite3.connect("mobile_money.db")
    cursor = conn.cursor()
    cursor.execute("""
        SELECT * FROM transactions
        ORDER BY timestamp DESC
        LIMIT ?
    """, (limit,))
    transactions = cursor.fetchall()
    conn.close()
    return transactions

def get_summary():
    conn   = sqlite3.connect("mobile_money.db")
    cursor = conn.cursor()

    cursor.execute("SELECT COUNT(*) FROM transactions")
    total = cursor.fetchone()[0]

    cursor.execute(
        "SELECT SUM(amount) FROM transactions WHERE type='received'"
    )
    received = cursor.fetchone()[0] or 0

    cursor.execute(
        "SELECT SUM(amount) FROM transactions WHERE type='sent'"
    )
    sent = cursor.fetchone()[0] or 0

    cursor.execute("""
        SELECT balance FROM transactions
        ORDER BY timestamp DESC LIMIT 1
    """)
    latest_balance = cursor.fetchone()
    balance = latest_balance[0] if latest_balance else 0

    conn.close()

    return {
        "total"          : total,
        "total_received" : received,
        "total_sent"     : sent,
        "latest_balance" : balance
    }

