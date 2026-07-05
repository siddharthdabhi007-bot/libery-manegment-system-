from datetime import datetime, timedelta
from pathlib import Path

def now_str(): return datetime.now().strftime("%Y-%m-%d %H:%M:%S")
def due_date(days=14): return (datetime.now()+timedelta(days=days)).date().isoformat()
def ensure_dirs(): Path("data/imports").mkdir(parents=True, exist_ok=True)
def money(v): return f"₹{float(v):,.2f}"
