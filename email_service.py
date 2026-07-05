import json, re, smtplib, threading
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from pathlib import Path

CONFIG_FILE="email_config.json"
def load_config(): return json.loads(Path(CONFIG_FILE).read_text()) if Path(CONFIG_FILE).exists() else {"enabled":False}
def save_config(cfg):
    try:
        Path(CONFIG_FILE).write_text(json.dumps(cfg, indent=2))
    except Exception:
        # best-effort save; ignore failures
        pass

class EmailService:
    def __init__(self): self.config=load_config()
    def is_enabled(self):
        self.config = load_config()
        c = self.config
        return bool(
            c.get("enabled") and
            str(c.get("sender_email"," ")).strip() and
            str(c.get("app_password"," ")).strip()
        )
    def send(self,to_email,subject,body,on_done=None):
        # refresh config each time in case user updated settings
        self.config = load_config()
        to_email = (to_email or "").strip()

        if not to_email or "@" not in to_email:
            if on_done: on_done(False,"Invalid email")
            return
        if not self.is_enabled():
            if on_done: on_done(False,"Email disabled. Setup email_config.json")
            return
        threading.Thread(target=self._send_sync,args=(to_email,subject,body,on_done),daemon=True).start()
    def _send_sync(self,to_email,subject,body,on_done=None):
        try:
            c=self.config; msg=MIMEMultipart("alternative")
            sender_email = str(c.get("sender_email","")).strip()
            app_password = re.sub(r"\s+", "", str(c.get("app_password","")))
            smtp_server = str(c.get("smtp_server","smtp.gmail.com")).strip()
            smtp_port = int(str(c.get("smtp_port",587)).strip())
            msg["Subject"]=subject; msg["From"]=f"{c.get('sender_name','Library SaaS')} <{sender_email}>"; msg["To"]=to_email
            html=f"<div style='font-family:Arial;padding:20px;background:#f6f8fb'><div style='background:white;padding:22px;border-radius:12px'><h2>{subject}</h2><pre style='font-family:Arial;white-space:pre-wrap'>{body}</pre></div></div>"
            msg.attach(MIMEText(body,"plain")); msg.attach(MIMEText(html,"html"))
            if smtp_port == 465:
                with smtplib.SMTP_SSL(smtp_server, smtp_port, timeout=30) as s:
                    s.login(sender_email, app_password)
                    s.sendmail(sender_email, [to_email], msg.as_string())
            else:
                with smtplib.SMTP(smtp_server, smtp_port, timeout=30) as s:
                    s.ehlo(); s.starttls(); s.ehlo()
                    s.login(sender_email, app_password)
                    s.sendmail(sender_email, [to_email], msg.as_string())
            if on_done: on_done(True,"Email sent")
        except Exception as exc:
            # detect authentication / bad credentials errors and return a clearer message
            err = str(exc)
            try:
                if isinstance(exc, smtplib.SMTPAuthenticationError) or '535' in err or 'BadCredentials' in err or 'Username and Password not accepted' in err:
                    # Do NOT auto-disable the config file. Provide guidance to the operator instead.
                    guidance = (
                        f"{err}.\nCheck that `sender_email` is correct, 2-Step Verification is enabled for the Gmail account, "
                        "and that `app_password` is a valid 16-character App Password (no spaces). "
                        "See https://support.google.com/mail/answer/185833 for details."
                    )
                    if on_done:
                        on_done(False, guidance)
                    return
            except Exception:
                pass
            if on_done:
                on_done(False, str(exc))
    def send_otp(self,to_email,otp, on_done=None): self.send(to_email,"Your Library System OTP",f"Your OTP is: {otp}\nDo not share this OTP.", on_done=on_done)
    def test_email(self,to_email,on_done=None): self.send(to_email,"Library System SMTP Test","This is a test email to verify your SMTP/email settings.", on_done=on_done)
    def issue_email(self,m,b,due, on_done=None):
        member_email = (m.get('email') or "").strip()
        sender_email = str(load_config().get('sender_email','')).strip()
        member_id = m.get('member_code') or m.get('member_id')
        subject = f"Book Issued - Member {member_id or ''}".strip()
        body = (
            f"Hello {m.get('name')},\n"
            f"Member ID: {member_id or 'N/A'}\n"
            f"Book issued: {b.get('title')}\n"
            f"ISBN: {b.get('isbn') or 'N/A'}\n"
            f"Due date: {due}"
        )
        if member_email:
            self.send(member_email, subject, body, on_done=on_done)
        else:
            if on_done: on_done(False,"Member email is invalid.")
    def return_email(self,m,b,penalty, on_done=None):
        member_email = (m.get('email') or "").strip()
        sender_email = str(load_config().get('sender_email','')).strip()
        member_id = m.get('member_code') or m.get('member_id')
        subject = f"Book Returned - Member {member_id or ''}".strip()
        body = (
            f"Hello {m.get('name')},\n"
            f"Member ID: {member_id or 'N/A'}\n"
            f"Thank you for returning: {b.get('title')}\n"
            f"ISBN: {b.get('isbn') or 'N/A'}\n"
            f"Penalty: ₹{penalty}"
        )
        if member_email:
            self.send(member_email, subject, body, on_done=on_done)
        else:
            if on_done: on_done(False,"Member email is invalid.")
    def overdue_email(self,m,b,days,penalty, on_done=None):
        member_email = (m.get('email') or "").strip()
        sender_email = str(load_config().get('sender_email','')).strip()
        member_id = m.get('member_code') or m.get('member_id')
        subject = f"Late Return Penalty - Member {member_id or ''}".strip()
        body = (
            f"Hello {m.get('name')},\n"
            f"Member ID: {member_id or 'N/A'}\n"
            f"Your return is late.\n"
            f"Book: {b.get('title')}\n"
            f"ISBN: {b.get('isbn') or 'N/A'}\n"
            f"Late days: {days}\n"
            f"Penalty: ₹{penalty}"
        )
        if member_email:
            self.send(member_email, subject, body, on_done=on_done)
        else:
            if on_done: on_done(False,"Member email is invalid.")

    def last_return_email(self, m, b, penalty, on_done=None):
        member_email = (m.get('email') or "").strip()
        member_id = m.get('member_code') or m.get('member_id')
        subject = f"All Books Returned - Member {member_id or ''}".strip()
        body = (
            f"Hello {m.get('name')},\n"
            f"Member ID: {member_id or 'N/A'}\n"
            "Thank you for returning your books. This return completes all currently issued books on your account.\n"
            f"Book returned: {b.get('title')}\n"
            f"ISBN: {b.get('isbn') or 'N/A'}\n"
            f"Penalty: ₹{penalty}\n"
            "If you borrow again, we look forward to serving you."
        )
        if member_email:
            self.send(member_email, subject, body, on_done=on_done)
        else:
            if on_done: on_done(False,"Member email is invalid.")

    def penalty_paid_email(self, m, b, days, penalty, on_done=None):
        member_email = (m.get('email') or "").strip()
        member_id = m.get('member_code') or m.get('member_id')
        subject = f"Penalty Charged - Member {member_id or ''}".strip()
        body = (
            f"Hello {m.get('name')},\n"
            f"Member ID: {member_id or 'N/A'}\n"
            f"Your return has incurred a late penalty.\n"
            f"Book: {b.get('title')}\n"
            f"ISBN: {b.get('isbn') or 'N/A'}\n"
            f"Late days: {days}\n"
            f"Penalty amount: ₹{penalty}\n"
            "Please pay the penalty at the library desk to complete the return."
        )
        if member_email:
            self.send(member_email, subject, body, on_done=on_done)
        else:
            if on_done: on_done(False,"Member email is invalid.")

    def penalty_payment_received_email(self, m, b, days, penalty, on_done=None):
        member_email = (m.get('email') or "").strip()
        member_id = m.get('member_code') or m.get('member_id')
        subject = f"Penalty Payment Received - Member {member_id or ''}".strip()
        body = (
            f"Hello {m.get('name')},\n"
            f"Member ID: {member_id or 'N/A'}\n"
            f"We have recorded your penalty payment.\n"
            f"Book: {b.get('title')}\n"
            f"ISBN: {b.get('isbn') or 'N/A'}\n"
            f"Late days: {days}\n"
            f"Amount paid: ₹{penalty}\n"
            "Thank you for clearing your penalty. You may return the book or borrow again once the current issue is resolved."
        )
        if member_email:
            self.send(member_email, subject, body, on_done=on_done)
        else:
            if on_done: on_done(False,"Member email is invalid.")

    def welcome_email(self, m, on_done=None):
        member_email = (m.get('email') or "").strip()
        sender_email = str(load_config().get('sender_email','')).strip()
        member_id = m.get('member_code') or m.get('member_id')
        subject = f"Welcome to the Library System"
        body = (
            f"Hello {m.get('name')},\n"
            f"Thank you for opening an account in our library system.\n"
            f"Member ID: {member_id or 'N/A'}\n"
            f"We are happy to have you on board and look forward to helping you borrow books easily.\n"
            "If you have any questions, feel free to contact the library staff."
        )
        if member_email:
            self.send(member_email, subject, body, on_done=on_done)
        else:
            if on_done: on_done(False,"Member email is invalid.")
