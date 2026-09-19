from groq import Groq
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request
from googleapiclient.discovery import build
import pickle
import os
import base64
from config import GROQ_API_KEY
from googleapiclient.errors import HttpError

groq_client = Groq(api_key=GROQ_API_KEY)
SCOPES      = [
    "https://www.googleapis.com/auth/gmail.readonly",
    "https://www.googleapis.com/auth/gmail.send"
]

def get_gmail_service():
    creds = None
    if os.path.exists("gmail_token.pickle"):
        with open("gmail_token.pickle", "rb") as token:
            creds = pickle.load(token)
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow  = InstalledAppFlow.from_client_secrets_file(
                "gmail_credentials.json", SCOPES
            )
            creds = flow.run_local_server(port=0)
        with open("gmail_token.pickle", "wb") as token:
            pickle.dump(creds, token)
    service = build("gmail", "v1", credentials=creds)
    # Debugging: Check the type and attributes of the service object
    print(f"Service object type: {type(service)}")
    print(f"Service object dir: {dir(service)}")
    return service

def get_unread_emails(max_results=10):
    try:
        service = get_gmail_service()
        # Debugging: Check if 'users' exists in the service object
        if not hasattr(service, 'users'):
            raise AttributeError("The 'users' member is not available in the service object.")

        results = service.users().messages().list(
            userId="me",
            labelIds=["UNREAD"],
            maxResults=max_results
        ).execute()

        messages = results.get("messages", [])
        if not messages:
            return []

        emails = []
        for msg in messages:
            message = service.users().messages().get(
                userId="me", id=msg["id"]
            ).execute()

            headers = message["payload"]["headers"]
            subject = next(
                (h["value"] for h in headers if h["name"] == "Subject"),
                "No Subject"
            )
            sender = next(
                (h["value"] for h in headers if h["name"] == "From"),
                "Unknown"
            )
            date = next(
                (h["value"] for h in headers if h["name"] == "Date"),
                "Unknown"
            )

            # Get body
            body = ""
            if "parts" in message["payload"]:
                for part in message["payload"]["parts"]:
                    if part["mimeType"] == "text/plain":
                        data = part["body"].get("data", "")
                        if data:
                            body = base64.urlsafe_b64decode(
                                data
                            ).decode("utf-8", errors="ignore")[:500]
                            break
            elif "body" in message["payload"]:
                data = message["payload"]["body"].get("data", "")
                if data:
                    body = base64.urlsafe_b64decode(
                        data
                    ).decode("utf-8", errors="ignore")[:500]

            emails.append({
                "id"     : msg["id"],
                "subject": subject,
                "sender" : sender,
                "date"   : date,
                "body"   : body
            })

        return emails
    except AttributeError as e:
        print(f"AttributeError: {e}")
        return []
    except HttpError as e:
        print(f"HttpError: {e}")
        return []

def summarise_email(email):
    try:
        summary = groq_client.chat.completions.create(
            model="openai/gpt-oss-120b",
            max_tokens=200,
            messages=[
                {
                    "role": "system",
                    "content": """Summarise this email
                    for Douglas in 2-3 sentences.
                    State who sent it and what
                    action if any is needed."""
                },
                {
                    "role": "user",
                    "content": f"""
                    From: {email['sender']}
                    Subject: {email['subject']}
                    Body: {email['body']}
                    """
                }
            ]
        )
        return summary.choices[0].message.content
    except HttpError as e:
        return f"Could not summarise: {e}"

def get_inbox_summary():
    emails = get_unread_emails()
    if not emails:
        return "No unread emails."

    summaries = []
    for email in emails[:5]:
        summary = summarise_email(email)
        summaries.append(
            f"FROM: {email['sender'][:50]}\n"
            f"SUBJECT: {email['subject']}\n"
            f"SUMMARY: {summary}\n"
        )

    return f"You have {len(emails)} unread emails.\n\n" + \
           "\n---\n".join(summaries)

