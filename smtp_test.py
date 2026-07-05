"""
Simple SMTP tester for the project's email_config.json.
Usage:
  python smtp_test.py recipient@example.com
If no recipient is provided, you'll be prompted.
This will attempt to authenticate and send a small test message using the configured SMTP server.
"""
import json
import smtplib
import sys
from pathlib import Path
from email.mime.text import MIMEText

CONFIG_FILE = Path("email_config.json")


def load_config():
    if not CONFIG_FILE.exists():
        print(f"Config file {CONFIG_FILE} not found.")
        sys.exit(1)
    try:
        return json.loads(CONFIG_FILE.read_text())
    except Exception as e:
        print("Failed to read config:", e)
        sys.exit(1)


def test_smtp(recipient):
    cfg = load_config()
    if not cfg.get("enabled"):
        print("Email sending is disabled in email_config.json. Set\n  \"enabled\": true\nthen re-run this test after updating credentials.")
        return
    smtp_server = cfg.get("smtp_server", "smtp.gmail.com")
    smtp_port = int(cfg.get("smtp_port", 587))
    sender = cfg.get("sender_email")
    password = cfg.get("app_password")
    if not sender or not password:
        print("sender_email or app_password missing in config.")
        return

    msg = MIMEText("This is a test message from your Library Management System.")
    msg["Subject"] = "SMTP Test"
    msg["From"] = sender
    msg["To"] = recipient

    print(f"Connecting to {smtp_server}:{smtp_port} as {sender} ...")
    try:
        with smtplib.SMTP(smtp_server, smtp_port, timeout=20) as s:
            s.ehlo()
            s.starttls()
            s.ehlo()
            s.login(sender, password)
            s.sendmail(sender, [recipient], msg.as_string())
        print("Success: Test email sent.")
    except smtplib.SMTPAuthenticationError as e:
        print("Authentication failed:", e)
        print("Likely causes: wrong password, or Gmail account needs 2-Step Verification + App Password.")
        print("See https://support.google.com/mail/answer/185833")
    except Exception as e:
        print("Failed to send test email:", e)


if __name__ == '__main__':
    recipient = None
    if len(sys.argv) > 1:
        recipient = sys.argv[1]
    else:
        recipient = input("Recipient email: ").strip()
    if not recipient or "@" not in recipient:
        print("Please provide a valid recipient email.")
        sys.exit(1)
    test_smtp(recipient)
