import africastalking
import sqlite3
from datetime import datetime
from groq import Groq
from config import GROQ_API_KEY

groq_client = Groq(api_key=GROQ_API_KEY)

# ── AFRICA'S TALKING SETUP ────────────────────
AT_USERNAME = "your-africastalking-username"
AT_API_KEY  = "your-africastalking-api-key"
AT_PHONE    = "+256730508948"

africastalking.initialize(
    username=AT_USERNAME,
    api_key=AT_API_KEY
)

voice = africastalking.Voice

def setup_database():
    conn   = sqlite3.connect("contacts.db")
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS contacts (
            id           INTEGER PRIMARY KEY,
            name         TEXT,
            phone_number TEXT,
            relationship TEXT,
            date_added   TEXT
        )
    """)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS call_log (
            id           INTEGER PRIMARY KEY,
            contact_name TEXT,
            phone_number TEXT,
            call_type    TEXT,
            duration     TEXT,
            timestamp    TEXT
        )
    """)
    conn.commit()
    conn.close()

setup_database()

def add_contact(name, phone_number, relationship=""):
    conn   = sqlite3.connect("contacts.db")
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO contacts
        (name, phone_number, relationship, date_added)
        VALUES (?, ?, ?, ?)
    """, (
        name, phone_number, relationship,
        datetime.now().strftime("%Y-%m-%d")
    ))
    conn.commit()
    conn.close()
    print(f"Contact added: {name}")

def get_contacts():
    conn   = sqlite3.connect("contacts.db")
    cursor = conn.cursor()
    cursor.execute(
        "SELECT * FROM contacts ORDER BY name"
    )
    contacts = cursor.fetchall()
    conn.close()
    return contacts

def delete_contact(contact_id):
    conn   = sqlite3.connect("contacts.db")
    cursor = conn.cursor()
    cursor.execute(
        "DELETE FROM contacts WHERE id=?",
        (contact_id,)
    )
    conn.commit()
    conn.close()

def make_call(phone_number, contact_name=""):
    try:
        # Ensure `voice` is properly initialized
        if not voice:
            raise ValueError("Voice service is not initialized.")

        # Make the call
        response = voice.call(
            callFrom=AT_PHONE,
            callTo=[phone_number]
        )

        # Log the call
        conn = sqlite3.connect("contacts.db")
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO call_log
            (contact_name, phone_number, call_type, timestamp)
            VALUES (?, ?, ?, ?)
        """, (
            contact_name, phone_number,
            "outgoing",
            datetime.now().strftime("%Y-%m-%d %H:%M")
        ))
        conn.commit()
        conn.close()

        print(f"Call initiated to {phone_number}")
        return True, f"Calling {contact_name or phone_number}"

    except sqlite3.Error as db_error:
        print(f"Database error: {db_error}")
        return False, f"Database error: {db_error}"

    except Exception as e:
        print(f"Call failed: {e}")
        return False, f"Call failed: {e}"

def get_call_log():
    conn   = sqlite3.connect("contacts.db")
    cursor = conn.cursor()
    cursor.execute("""
        SELECT * FROM call_log
        ORDER BY timestamp DESC
        LIMIT 20
    """)
    log = cursor.fetchall()
    conn.close()
    return log

def prepare_call_message(contact_name, purpose):
    message = groq_client.chat.completions.create(
        model="openai/gpt-oss-120b",
        max_tokens=200,
        messages=[
            {
                "role": "system",
                "content": """You are Zuko helping
                Douglas prepare for a phone call.
                Give a brief talking point guide."""
            },
            {
                "role": "user",
                "content": f"""
                Calling: {contact_name}
                Purpose: {purpose}

                Give Douglas 3-4 key talking points
                for this call. Under 100 words.
                """
            }
        ]
    )
    return message.choices[0].message.content

# Explicitly expose functions for import
__all__ = [
    "add_contact",
    "get_contacts",
    "delete_contact",
    "make_call",
    "get_call_log",
    "prepare_call_message"
]

