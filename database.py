import re
import sqlite3
from datetime import date
from config import DB_FILE, DEFAULT_ADMIN_USERNAME, DEFAULT_ADMIN_PASSWORD, ISSUE_DAYS
from security import hash_password, verify_password
from utils import now_str, due_date

class DatabaseManager:
    def __init__(self, db_file=DB_FILE):
        self.conn = sqlite3.connect(db_file)
        self.conn.row_factory = sqlite3.Row
        self.create_tables()
        self.create_default_admin()

    def create_tables(self):
        c = self.conn.cursor()
        c.execute("""CREATE TABLE IF NOT EXISTS users(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            full_name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            mobile TEXT UNIQUE NOT NULL,
            role TEXT DEFAULT 'admin',
            created_at TEXT NOT NULL
        )""")
        c.execute("""CREATE TABLE IF NOT EXISTS members(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            member_code TEXT UNIQUE NOT NULL,
            name TEXT NOT NULL,
            email TEXT NOT NULL,
            mobile TEXT NOT NULL,
            course TEXT,
            created_at TEXT NOT NULL
        )""")
        c.execute("""CREATE TABLE IF NOT EXISTS books(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            isbn TEXT UNIQUE,
            title TEXT NOT NULL,
            author TEXT,
            category TEXT,
            quantity INTEGER DEFAULT 1,
            available INTEGER DEFAULT 1,
            price REAL DEFAULT 0,
            created_at TEXT NOT NULL
        )""")
        c.execute("""CREATE TABLE IF NOT EXISTS issues(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            book_id INTEGER NOT NULL,
            member_id INTEGER NOT NULL,
            issue_date TEXT NOT NULL,
            due_date TEXT NOT NULL,
            return_date TEXT,
            penalty REAL DEFAULT 0,
            penalty_paid INTEGER DEFAULT 0,
            penalty_paid_amount REAL DEFAULT 0,
            penalty_paid_date TEXT,
            status TEXT DEFAULT 'issued'
        )""")
        c.execute("""CREATE TABLE IF NOT EXISTS imports(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            original_file TEXT,
            saved_file TEXT,
            imported_count INTEGER,
            skipped_count INTEGER DEFAULT 0,
            updated_count INTEGER DEFAULT 0,
            imported_at TEXT NOT NULL
        )""")
        self.conn.commit()
        self._ensure_issue_payment_columns()

    def _ensure_issue_payment_columns(self):
        cols = [r["name"] for r in self.conn.execute("PRAGMA table_info(issues)").fetchall()]
        if "penalty_paid" not in cols:
            self.conn.execute("ALTER TABLE issues ADD COLUMN penalty_paid INTEGER DEFAULT 0")
        if "penalty_paid_amount" not in cols:
            self.conn.execute("ALTER TABLE issues ADD COLUMN penalty_paid_amount REAL DEFAULT 0")
        if "penalty_paid_date" not in cols:
            self.conn.execute("ALTER TABLE issues ADD COLUMN penalty_paid_date TEXT")
        self.conn.commit()

    def create_default_admin(self):
        if not self.conn.execute("SELECT id FROM users WHERE username=?", (DEFAULT_ADMIN_USERNAME,)).fetchone():
            self.conn.execute(
                "INSERT INTO users(username,password_hash,full_name,email,mobile,role,created_at) VALUES(?,?,?,?,?,?,?)",
                (DEFAULT_ADMIN_USERNAME, hash_password(DEFAULT_ADMIN_PASSWORD), "Default Admin", "admin@library.local", "9999999999", "admin", now_str())
            )
            self.conn.commit()

    def create_user(self, username, password, full_name, email, mobile):
        self.conn.execute(
            "INSERT INTO users(username,password_hash,full_name,email,mobile,role,created_at) VALUES(?,?,?,?,?,?,?)",
            (username, hash_password(password), full_name, email, mobile, "admin", now_str())
        )
        self.conn.commit()

    def login(self, username, password):
        r = self.conn.execute("SELECT * FROM users WHERE username=?", (username,)).fetchone()
        return dict(r) if r and verify_password(password, r["password_hash"]) else None

    def add_member(self, code, name, email, mobile, course=""):
        self.conn.execute(
            "INSERT INTO members(member_code,name,email,mobile,course,created_at) VALUES(?,?,?,?,?,?)",
            (code, name, email, mobile, course, now_str())
        )
        self.conn.commit()

    def list_members(self, q=""):
        q = f"%{q}%"
        return [dict(r) for r in self.conn.execute(
            "SELECT * FROM members WHERE name LIKE ? OR member_code LIKE ? OR email LIKE ? ORDER BY id DESC",
            (q, q, q)
        )]

    def _num_int(self, value, default=1):
        try:
            n = int(float(str(value).replace(',', '').strip()))
            return max(0, n)
        except Exception:
            return default

    def _num_float(self, value, default=0.0):
        try:
            return float(str(value).replace(',', '').replace('₹', '').strip())
        except Exception:
            return default

    def add_or_update_book(self, isbn, title, author="", category="", quantity=1, price=0):
        title = str(title or "").strip()
        if not title:
            raise ValueError("Book title is required")

        isbn = str(isbn or "").strip()
        if isbn == "":
            isbn = None  # important: UNIQUE allows many NULL values but not many empty strings

        quantity = self._num_int(quantity, 1)
        price = self._num_float(price, 0)
        author = str(author or "").strip()
        category = str(category or "").strip()
        c = self.conn.cursor()

        if isbn:
            old = c.execute("SELECT id FROM books WHERE isbn=?", (isbn,)).fetchone()
            if old:
                c.execute("""
                    UPDATE books
                    SET title=?, author=?, category=?, quantity=quantity+?, available=available+?, price=?
                    WHERE isbn=?
                """, (title, author, category, quantity, quantity, price, isbn))
                self.conn.commit()
                return "updated"

        c.execute("""
            INSERT INTO books(isbn,title,author,category,quantity,available,price,created_at)
            VALUES(?,?,?,?,?,?,?,?)
        """, (isbn, title, author, category, quantity, quantity, price, now_str()))
        self.conn.commit()
        return "inserted"

    def list_books(self, q=""):
        q = f"%{q}%"
        return [dict(r) for r in self.conn.execute(
            "SELECT * FROM books WHERE title LIKE ? OR author LIKE ? OR COALESCE(isbn,'') LIKE ? OR category LIKE ? ORDER BY id DESC",
            (q, q, q, q)
        )]

    def get_book(self, book_id):
        r = self.conn.execute("SELECT * FROM books WHERE id=?", (book_id,)).fetchone()
        return dict(r) if r else None

    def get_member(self, member_id):
        r = self.conn.execute("SELECT * FROM members WHERE id=?", (member_id,)).fetchone()
        return dict(r) if r else None

    def delete_member(self, member_id):
        if not self.get_member(member_id):
            raise ValueError("Member not found")
        active = self.conn.execute("SELECT 1 FROM issues WHERE member_id=? AND status='issued'", (member_id,)).fetchone()
        if active:
            raise ValueError("Cannot delete member while they have issued books.")
        self.conn.execute("DELETE FROM members WHERE id=?", (member_id,))
        self.conn.commit()

    def issue_book(self, book_id, member_id, days=None):
        b = self.get_book(book_id)
        if not b or b["available"] <= 0:
            raise ValueError("Book is not available")
        if not self.get_member(member_id):
            raise ValueError("Member not found")
        # allow overriding the default issue days (must be int); fallback to ISSUE_DAYS
        try:
            d = int(days) if days is not None else ISSUE_DAYS
        except Exception:
            d = ISSUE_DAYS
        dd = due_date(d)
        cur = self.conn.cursor()
        cur.execute("INSERT INTO issues(book_id,member_id,issue_date,due_date,status) VALUES(?,?,?,?,?)", (book_id, member_id, now_str()[:10], dd, "issued"))
        cur.execute("UPDATE books SET available=available-1 WHERE id=?", (book_id,))
        self.conn.commit()
        return cur.lastrowid, dd

    def return_book(self, issue_id, penalty):
        r = self.conn.execute("SELECT * FROM issues WHERE id=? AND status='issued'", (issue_id,)).fetchone()
        if not r:
            raise ValueError("Issue record not found")
        self.conn.execute("UPDATE issues SET return_date=?, penalty=?, status='returned' WHERE id=?", (now_str()[:10], penalty, issue_id))
        self.conn.execute("UPDATE books SET available=available+1 WHERE id=?", (r["book_id"],))
        self.conn.commit()
        return dict(r)

    def mark_penalty_paid(self, issue_id, amount):
        self.conn.execute(
            "UPDATE issues SET penalty_paid=1, penalty_paid_amount=?, penalty_paid_date=? WHERE id=?",
            (amount, now_str()[:10], issue_id)
        )
        self.conn.commit()

    def get_issue(self, issue_id):
        r = self.conn.execute("SELECT * FROM issues WHERE id=?", (issue_id,)).fetchone()
        return dict(r) if r else None

    def get_issue_details(self, issue_id):
        sql = """
            SELECT i.*, b.title, b.isbn, m.name, m.email, m.mobile, m.member_code
            FROM issues i
            JOIN books b ON i.book_id=b.id
            JOIN members m ON i.member_id=m.id
            WHERE i.id=?
        """
        r = self.conn.execute(sql, (issue_id,)).fetchone()
        return dict(r) if r else None

    def active_issue_count_for_member(self, member_id):
        r = self.conn.execute(
            "SELECT COUNT(*) FROM issues WHERE member_id=? AND status='issued'",
            (member_id,)
        ).fetchone()
        return int(r[0]) if r else 0

    def active_issues(self, q=""):
        q = f"%{q}%"
        sql = """
            SELECT i.*, b.title, b.isbn, b.price, m.name, m.email, m.mobile, m.member_code
            FROM issues i
            JOIN books b ON i.book_id=b.id
            JOIN members m ON i.member_id=m.id
            WHERE i.status='issued' AND (b.title LIKE ? OR m.name LIKE ? OR m.member_code LIKE ?)
            ORDER BY i.id DESC
        """
        return [dict(r) for r in self.conn.execute(sql, (q, q, q))]

    def overdue_issues(self, q=""):
        q = f"%{q}%"
        today = date.today().isoformat()
        sql = """
            SELECT i.*, b.title, b.isbn, b.price, m.name, m.email, m.mobile, m.member_code
            FROM issues i
            JOIN books b ON i.book_id=b.id
            JOIN members m ON i.member_id=m.id
            WHERE i.status='issued' AND i.due_date < ? AND (b.title LIKE ? OR m.name LIKE ? OR m.member_code LIKE ?)
            ORDER BY i.id DESC
        """
        return [dict(r) for r in self.conn.execute(sql, (today, q, q, q))]

    def stats(self):
        c = self.conn.cursor()
        return dict(
            titles=c.execute("SELECT COUNT(*) FROM books").fetchone()[0],
            total_books=c.execute("SELECT COALESCE(SUM(quantity),0) FROM books").fetchone()[0],
            available=c.execute("SELECT COALESCE(SUM(available),0) FROM books").fetchone()[0],
            members=c.execute("SELECT COUNT(*) FROM members").fetchone()[0],
            issued=c.execute("SELECT COUNT(*) FROM issues WHERE status='issued'").fetchone()[0],
            value=c.execute("SELECT COALESCE(SUM(quantity*price),0) FROM books").fetchone()[0]
        )

    def save_import_log(self, original, saved, count, skipped=0, updated=0):
        try:
            self.conn.execute(
                "INSERT INTO imports(original_file,saved_file,imported_count,skipped_count,updated_count,imported_at) VALUES(?,?,?,?,?,?)",
                (original, saved, count, skipped, updated, now_str())
            )
        except sqlite3.OperationalError:
            self.conn.execute(
                "INSERT INTO imports(original_file,saved_file,imported_count,imported_at) VALUES(?,?,?,?)",
                (original, saved, count, now_str())
            )
        self.conn.commit()

    def delete_book(self, book_id):
        c = self.conn.cursor()
        r = c.execute("SELECT id FROM issues WHERE book_id=? AND status='issued'", (book_id,)).fetchone()
        if r:
            raise ValueError("This book is currently issued and cannot be deleted.")
        c.execute("DELETE FROM books WHERE id=?", (book_id,))
        c.execute("DELETE FROM issues WHERE book_id=?", (book_id,))
        
        # Reset AUTOINCREMENT if no books are left in the database
        count = c.execute("SELECT COUNT(*) FROM books").fetchone()[0]
        if count == 0:
            c.execute("DELETE FROM sqlite_sequence WHERE name='books'")
            c.execute("DELETE FROM sqlite_sequence WHERE name='issues'")
            
        self.conn.commit()

    def delete_all_books(self):
        c = self.conn.cursor()
        c.execute("DELETE FROM books")
        c.execute("DELETE FROM issues")
        c.execute("DELETE FROM sqlite_sequence WHERE name='books'")
        c.execute("DELETE FROM sqlite_sequence WHERE name='issues'")
        self.conn.commit()

    def _normalize_mobile(self, mobile):
        mobile = re.sub(r"\D", "", str(mobile or ""))
        if mobile.startswith("91") and len(mobile) == 12:
            mobile = mobile[2:]
        return mobile

    def _normalize_email(self, email):
        return str(email or "").strip().lower()

    def find_user_by_username_and_contact(self, username, email_or_mobile):
        username = str(username or "").strip()
        contact = str(email_or_mobile or "").strip()
        if "@" in contact:
            contact = self._normalize_email(contact)
            r = self.conn.execute("SELECT * FROM users WHERE username=? AND LOWER(email)=?", (username, contact)).fetchone()
        else:
            contact = self._normalize_mobile(contact)
            r = self.conn.execute("SELECT * FROM users WHERE username=? AND mobile=?", (username, contact)).fetchone()
        return dict(r) if r else None

    def reset_password(self, username, email_or_mobile, new_password):
        user = self.find_user_by_username_and_contact(username, email_or_mobile)
        if not user:
            raise ValueError("No matching user found with the provided username and contact details.")
        c = self.conn.cursor()
        c.execute("UPDATE users SET password_hash=? WHERE id=?", 
                  (hash_password(new_password.strip()), user["id"]))
        self.conn.commit()


