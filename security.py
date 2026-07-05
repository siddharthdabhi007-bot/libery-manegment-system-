import hashlib, os, random

def hash_password(password, salt=None):
    salt = salt or os.urandom(16).hex()
    digest = hashlib.sha256((salt+password).encode()).hexdigest()
    return f"{salt}${digest}"

def verify_password(password, saved_hash):
    try: salt, digest = saved_hash.split("$",1)
    except ValueError: return False
    return hashlib.sha256((salt+password).encode()).hexdigest() == digest

def generate_otp():
    return f"{random.randint(100000, 999999):06d}"
