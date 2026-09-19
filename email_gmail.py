from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email import encoders
import os
import pickle
import base64
from email.mime.text import MIMEText
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request
from googleapiclient.discovery import build

# Gmail API permission scope
SCOPES = ["https://www.googleapis.com/auth/gmail.send"]

def get_gmail_service():
    creds = None

    # Load saved login if it exists
    if os.path.exists("gmail_token.pickle"):
        with open("gmail_token.pickle", "rb") as token:
            creds = pickle.load(token)

    # If no saved login or it expired, log in again
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            # Refresh automatically if possible
            creds.refresh(Request())
        else:
            # Open browser for Google login
            flow = InstalledAppFlow.from_client_secrets_file(
                "gmail_credentials.json", SCOPES
            )
            creds = flow.run_local_server(port=0)

        # Save login for next time
        with open("gmail_token.pickle", "wb") as token:
            pickle.dump(creds, token)

    # Return the connected Gmail service
    try:
        service = build("gmail", "v1", credentials=creds)
        print("Service object initialized:", service)
        if not hasattr(service, 'users'):
            raise AttributeError("The Gmail service object is missing the 'users' attribute.")
        return service
    except AttributeError as attr_err:
        print(f"Service Initialization Error: {attr_err}")
        return None
    except ValueError as val_err:
        print(f"Value Error: {val_err}")
        return None
    except Exception as e:
        print(f"Unexpected Error: {e}")
        return None

def send_email(to_address, email_subject, email_body):
    try:
        print("Connecting to Gmail API...")
        service = get_gmail_service()
        if not service:
            print("Failed to initialize Gmail service.")
            return

        message = MIMEMultipart()
        message["to"] = to_address
        message["subject"] = email_subject
        message.attach(MIMEText(email_body, "plain"))

        raw_message = base64.urlsafe_b64encode(
            message.as_bytes()
        ).decode("utf-8")

        if not hasattr(service, 'users'):
            raise AttributeError("The Gmail service object is missing the 'users' attribute.")

        service.users().messages().send(
            userId="me",
            body={"raw": raw_message}
        ).execute()

        print("Email sent successfully!")

    except AttributeError as attr_err:
        print(f"Service Error: {attr_err}")
    except ValueError as val_err:
        print(f"Value Error: {val_err}")
    except Exception as e:
        print(f"Unexpected Error: {e}")

if __name__ == "__main__":
    to = input("Enter recipient email: ")
    subject = "Test Email from Gmail API"
    body = "This is a test email sent from the Gmail API script."
    try:
        send_email(to, subject, body)
        print("Email sent successfully!")
    except Exception as e:
        print(f"Failed to send email: {e}")

def send_email_with_attachment(to_address, email_subject, email_body, attachment_path):
    # Updated parameter names to avoid redefinition
    try:
        print("Connecting to Gmail API...")
        service = get_gmail_service()

        # Build multipart message
        message = MIMEMultipart()
        message["To"] = to_address
        message["Subject"] = email_subject

        # Add body
        message.attach(MIMEText(email_body, "plain"))

        # Attach CV file
        with open(attachment_path, "rb") as f:
            part = MIMEBase("application", "octet-stream")
            part.set_payload(f.read())

        encoders.encode_base64(part)
        part.add_header(
            "Content-Disposition",
            f"attachment; filename={os.path.basename(attachment_path)}"
        )
        message.attach(part)

        # Encode and send
        if hasattr(service, 'users'):
            service.users().messages().send(
                userId="me",
                body={"raw": base64.urlsafe_b64encode(message.as_bytes()).decode("utf-8")}
            ).execute()

        print(f"Email with CV sent to {to_address}")
    except ValueError as e:
        print(f"Value error: {e}")
    except KeyError as e:
        print(f"Key error: {e}")
    except Exception as e:
        print(f"Unexpected error: {e}")





