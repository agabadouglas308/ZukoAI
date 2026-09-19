import smtplib
from email.mime.text import MIMEText
import ssl
import socket

def send_email(to_address, subject, body):
    try:
        #Your Gmail address and app password
        my_email = "agabadouglas308@gmail.com"    
        my_password = "bqro nnrg xjmr cuwk"
        
        #Build the email message
        message = MIMEText(body)
        message["Subject"] = subject
        message["From"] = my_email
        message["To"] = to_address

        print("Attempting to connect to Gmail SMTP server...")
        
        #Test basic network connectivity
        try:
            socket.gethostbyname("smtp.gmail.com")
            print("✓ DNS resolution successful")
        except socket.gaierror:
            print("✗ Cannot resolve smtp.gmail.com")
            raise
        
        #Create SSL context for secure connection
        context = ssl.create_default_context()
        print("Connecting to smtp.gmail.com:587 with SMTP_SSL...")
        context = ssl.create_default_context()
        server = smtplib.SMTP_SSL("smtp.gmail.com", 587, context=context, timeout=10)
        print("✓ Connected to SMTP server")
        
        print("Logging in...")
        server.login(my_email, my_password)
        print("✓ Login successful")
        
        print("Sending email...")
        server.sendmail(my_email, to_address, message.as_string())
        print("✓ Email sent")
        
        server.quit()
        print("\n✓ Email sent successfully!")
        
    except socket.error as e:
        print(f"✗ Network error: {e}")
        print("\nTroubleshooting: Check your firewall/antivirus settings")
    except smtplib.SMTPAuthenticationError as e:
        print(f"✗ Authentication failed: {e}")
        print("Check if Gmail app password is correct")
    except Exception as e:
        print(f"✗ Error: {e}")

#Now call the function 
send_email("agabadouglas308@gmail.com","Hello from ZUKO 1.0", "My agent sent this.")
    
