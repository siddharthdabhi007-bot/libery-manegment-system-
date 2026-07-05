import re

def valid_email(email): return bool(re.match(r"^[\w\.-]+@[\w\.-]+\.\w+$", email or ""))
def valid_mobile(mobile): return bool(re.match(r"^[6-9]\d{9}$", mobile or ""))
def not_empty(*values): return all(str(v).strip() for v in values)
