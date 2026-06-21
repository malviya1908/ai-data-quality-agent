import os
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()

SENDER_EMAIL = os.getenv("SENDER_EMAIL")
SENDER_APP_PASSWORD = os.getenv("SENDER_APP_PASSWORD")
RECIPIENT_EMAIL = os.getenv("RECIPIENT_EMAIL")


def send_quality_report(report_text: str, status: str = "UNKNOWN"):
    # build email with subject reflecting pass/fail status and today's date
    subject = f"Data Quality Report — orders — {datetime.today().strftime('%Y-%m-%d')} — {status}"

    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = SENDER_EMAIL
    msg["To"] = RECIPIENT_EMAIL

    body = MIMEText(report_text, "plain")
    msg.attach(body)

    # send via Gmail SMTP on port 465 with SSL
    with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
        server.login(SENDER_EMAIL, SENDER_APP_PASSWORD)
        server.sendmail(SENDER_EMAIL, RECIPIENT_EMAIL, msg.as_string())

    masked = "your_email_id" + RECIPIENT_EMAIL[RECIPIENT_EMAIL.index("@"):]
    print(f"Report emailed to {masked} | Status: {status}")
