import re
import sqlite3
import tkinter as tk
from tkinter import ttk, messagebox
from animations import LibraryAnimation
from security import generate_otp
from validators import valid_email, valid_mobile, not_empty
from email_service import EmailService
from sms_service import SMSService
from style import *

class LoginWindow(tk.Frame):
    def __init__(self, root, db, on_success):
        super().__init__(root, bg=BG)
        self.root = root
        self.db = db
        self.on_success = on_success
        self.email = EmailService()
        self.sms = SMSService()
        self.pending = None
        self.otp_verified = False
        self.pack(fill="both", expand=True)
        self.build()

    def build(self):
        canvas = tk.Canvas(self, highlightthickness=0, bg=BG)
        canvas.pack(fill="both", expand=True)
        LibraryAnimation(canvas)

    
        card = tk.Frame(canvas, bg=CARD, highlightthickness=1, highlightbackground=BORDER)
        card.place(relx=.5, rely=.5, anchor="center", width=540, height=720)
        tk.Label(card, text="Welcome Back", bg=CARD, fg=TEXT, font=("Segoe UI", 24, "bold")).pack(pady=(12, 2))
        tk.Label(card, text="Login or create new admin account", bg=CARD, fg=MUTED, font=("Segoe UI", 9)).pack()

        tabs = ttk.Notebook(card)
        tabs.pack(fill="both", expand=True, padx=16, pady=10)
        login = tk.Frame(tabs, bg=CARD)
        reg = tk.Frame(tabs, bg=CARD)
        forgot = tk.Frame(tabs, bg=CARD)
        tabs.add(login, text="Login")
        tabs.add(reg, text="New Account")
        tabs.add(forgot, text="Forgot Password")

        self.u = tk.StringVar(value="admin")
        self.p = tk.StringVar(value="admin123")
        self._field(login, "Username", self.u)
        self._field(login, "Password", self.p, show="*")
        ttk.Button(login, text="Login", style="Small.TButton", command=self.do_login).pack(fill="x", padx=16, pady=(18, 8))
        ttk.Button(login, text="Exit System", style="Small.TButton", command=self.root.destroy).pack(fill="x", padx=16, pady=(0, 8))
        tk.Label(login, text="Default login: admin / admin123", bg=CARD, fg=MUTED).pack(anchor="w", padx=16)

        self.ru = tk.StringVar(); self.rp = tk.StringVar(); self.rn = tk.StringVar(); self.re = tk.StringVar(); self.rm = tk.StringVar(); self.ro = tk.StringVar(); self.mode = tk.StringVar(value="email")
        for name, var, show in [("Full Name", self.rn, None), ("Password", self.rp, "*"), ("Email", self.re, None), ("Mobile Number", self.rm, None)]:
            self._field(reg, name, var, show)
        tk.Label(reg, text="Username will be generated automatically from your email.", bg=CARD, fg=MUTED, font=("Segoe UI", 9)).pack(anchor="w", padx=16, pady=(1, 4))
        mode_box = tk.Frame(reg, bg=CARD)
        mode_box.pack(fill="x", padx=16, pady=(4, 0))
        ttk.Radiobutton(mode_box, text="OTP Email", variable=self.mode, value="email", style="Small.TRadiobutton").pack(side="left")
        ttk.Radiobutton(mode_box, text="OTP Mobile", variable=self.mode, value="mobile", style="Small.TRadiobutton").pack(side="left", padx=10)
        ttk.Button(reg, text="Send OTP", style="Small.TButton", command=self.send_otp).pack(fill="x", pady=4, padx=16)
        ttk.Button(reg, text="Test Email Config", style="Small.TButton", command=self.test_email_config).pack(fill="x", pady=(0, 8), padx=16)
        tk.Label(reg, text="OTP Verification", bg=CARD, fg=TEXT, font=("Segoe UI", 10, "bold")).pack(anchor="w", padx=16, pady=(6, 2))

        otp_row = tk.Frame(reg, bg="#f8fafc", highlightthickness=1, highlightbackground="#94a3b8", bd=1)
        otp_row.pack(fill="x", padx=16, pady=(2, 6))

        tk.Label(otp_row, text="Enter OTP Code", bg="#f8fafc", fg=TEXT, font=("Segoe UI", 9, "bold")).pack(anchor="w", padx=12, pady=(7, 2))

        otp_input_row = tk.Frame(otp_row, bg="#f8fafc")
        otp_input_row.pack(fill="x", padx=12, pady=(0, 7))

        ttk.Entry(otp_input_row, textvariable=self.ro, font=("Segoe UI", 11, "bold"), justify="center").pack(side="left", fill="x", expand=True, ipady=4)
        ttk.Button(otp_input_row, text="Verify OTP", style="Small.TButton", command=self.verify_otp).pack(side="left", padx=(8, 0))

        self.otp_status = tk.Label(otp_row, text="OTP not sent yet.", bg="#f8fafc", fg="#64748b", font=("Segoe UI", 8))
        self.otp_status.pack(anchor="w", padx=12, pady=(0, 7))

        ttk.Button(reg, text="Create Account", style="Small.TButton", command=self.create_account).pack(fill="x", pady=(2, 6), padx=16)

        self.fu = tk.StringVar(); self.fcontact = tk.StringVar(); self.fo = tk.StringVar(); self.fn = tk.StringVar(); self.reset_pending = None
        self._field(forgot, "Username", self.fu)
        self._field(forgot, "Email or Mobile Number", self.fcontact)
        ttk.Button(forgot, text="Send OTP", style="Small.TButton", command=self.send_reset_otp).pack(fill="x", pady=4, padx=16)
        self._field(forgot, "Enter OTP", self.fo)
        self._field(forgot, "New Password", self.fn, show="*")
        ttk.Button(forgot, text="Reset Password", style="Small.TButton", command=self.do_reset_password).pack(fill="x", pady=4, padx=16)

        self.root.bind("<Escape>", lambda e: self.root.attributes("-fullscreen", False))

    def _field(self, parent, name, var, show=None):
        tk.Label(parent, text=name, bg=CARD, fg=TEXT, font=("Segoe UI", 9)).pack(anchor="w", padx=16, pady=(5, 1))
        row = tk.Frame(parent, bg=CARD)
        row.pack(fill="x", padx=16, ipady=2)
        entry = ttk.Entry(row, textvariable=var, show=show or "", font=("Segoe UI", 9))
        entry.pack(side="left", fill="x", expand=True)
        if show:
            var_show = tk.BooleanVar(value=False)
            cb = ttk.Checkbutton(row, text="Show", variable=var_show, command=lambda e=entry, v=var_show: self._toggle_show(e, v))
            cb.pack(side="left", padx=(8, 0))
        return entry

    def _toggle_show(self, entry, var_show):
        try:
            if var_show.get():
                entry.config(show="")
            else:
                entry.config(show="*")
        except Exception:
            pass

    def _clean_mobile(self, mobile):
        mobile = re.sub(r"\D", "", str(mobile))
        if mobile.startswith("91") and len(mobile) == 12:
            mobile = mobile[2:]
        return mobile

    def _normalize_contact(self, contact):
        contact = str(contact or "").strip()
        if "@" in contact:
            return contact.lower()
        return self._clean_mobile(contact)

    def _generate_username(self):
        base = self.re.get().strip().split("@", 1)[0] if self.re.get().strip() else self.rn.get().strip().lower().replace(" ", "")
        base = re.sub(r"[^a-z0-9]", "", base.lower())
        if not base:
            base = "user"
        username = base
        counter = 1
        while self.db.conn.execute("SELECT 1 FROM users WHERE username=?", (username,)).fetchone():
            username = f"{base}{counter}"
            counter += 1
        return username

    def do_login(self):
        user = self.db.login(self.u.get().strip(), self.p.get().strip())
        if user:
            self.destroy()
            self.on_success(user)
        else:
            messagebox.showerror("Login failed", "Wrong username or password")

    def send_otp(self):
        email = None
        if self.mode.get() == "email":
            if not not_empty(self.rn.get(), self.rp.get(), self.re.get()):
                messagebox.showwarning("Missing", "Fill full name, password, and email first")
                return
            email = self.re.get().strip()
            if not valid_email(email):
                messagebox.showerror("Email", "Enter valid email")
                return
            self.re.set(email)
        else:
            if not not_empty(self.rn.get(), self.rp.get(), self.rm.get()):
                messagebox.showwarning("Missing", "Fill full name, password, and mobile number first")
                return
            cleaned = self._clean_mobile(self.rm.get())
            self.rm.set(cleaned)
            if not valid_mobile(cleaned):
                messagebox.showerror("Mobile", "Enter valid 10 digit mobile number")
                return

        otp = generate_otp()
        self.pending = otp
        self.otp_verified = False

        def _set_otp_status(message, color="#22c55e"):
            self.otp_status.config(text=message, fg=color)

        if self.mode.get() == "email":
            if self.email.is_enabled():
                def _on_done(ok, msg):
                    if ok:
                        self.root.after(0, lambda: messagebox.showinfo("OTP", "OTP sent to your email. Please check your inbox."))
                        self.root.after(0, lambda: _set_otp_status("OTP sent. Enter it in the box below and click Verify OTP.", "#22c55e"))
                    else:
                        self.root.after(0, lambda: messagebox.showwarning("OTP Failed", f"Could not send OTP email: {msg}\nFor testing, your OTP is: {otp}"))
                        self.root.after(0, lambda: _set_otp_status("OTP not delivered. Use the displayed OTP for testing.", "#ef4444"))
                self.email.send_otp(email, otp, on_done=_on_done)
            else:
                messagebox.showinfo("OTP (Dev Mode)", f"Email sending is not configured.\nFor development/testing, your OTP is: {otp}")
                _set_otp_status("OTP not delivered by email. Use the displayed OTP for testing.", "#f97316")
        else:
            mobile = self._clean_mobile(self.rm.get())
            self.rm.set(mobile)

            ok, msg = self.sms.send_otp(mobile, otp)
            if ok:
                messagebox.showinfo("OTP", "OTP sent to your mobile.")
                _set_otp_status("OTP sent. Enter it in the box below and click Verify OTP.", "#22c55e")
            else:
                messagebox.showwarning("OTP Failed", f"Could not send OTP SMS: {msg}")
                _set_otp_status("OTP not delivered by SMS.", "#ef4444")

    def verify_otp(self):
        if not self.pending:
            messagebox.showwarning("OTP", "Send OTP first")
            return
        entered = self.ro.get().strip()
        if not entered:
            messagebox.showwarning("OTP", "Enter the OTP")
            return
        if entered != self.pending:
            self.otp_verified = False
            self.otp_status.config(text="Wrong OTP. Try again.", fg="#ef4444")
            messagebox.showerror("OTP", "Wrong OTP")
            return
        self.otp_verified = True
        self.otp_status.config(text="OTP verified. You can create your account.", fg="#22c55e")
        messagebox.showinfo("OTP", "OTP verified successfully. Now click Create Account.")

    def create_account(self):
        if not self.pending:
            messagebox.showwarning("OTP", "Send OTP first")
            return
        if self.ro.get().strip() != self.pending:
            self.otp_verified = False
            self.otp_status.config(text="Wrong OTP. Please enter correct OTP.", fg="#ef4444")
            messagebox.showerror("OTP", "Wrong OTP")
            return
        self.otp_verified = True
        username = self.ru.get().strip() or self._generate_username()
        try:
            self.db.create_user(username, self.rp.get().strip(), self.rn.get().strip(), self.re.get().strip(), self.rm.get().strip())
            messagebox.showinfo("Success", f"Account created. Your username is {username}. Now login.")
            self.pending = None
            self.otp_verified = False
            self.ru.set(username); self.rp.set(""); self.rn.set(""); self.re.set(""); self.rm.set(""); self.ro.set("")
            self.otp_status.config(text="", fg="#22c55e")
        except sqlite3.IntegrityError:
            messagebox.showerror("Error", "Email or mobile already exists.")
        except Exception as e:
            messagebox.showerror("Error", str(e))

    def test_email_config(self):
        email = self.re.get().strip()
        if not email:
            messagebox.showwarning("Email", "Enter your email on the registration form first.")
            return
        if not valid_email(email):
            messagebox.showerror("Email", "Enter valid email")
            return
        if not self.email.is_enabled():
            messagebox.showwarning("Email", "Email sending is not configured. Check email_config.json.")
            return

        def _on_done(ok, msg):
            if ok:
                self.root.after(0, lambda: messagebox.showinfo("Test Email", "Test email sent successfully. Please check your inbox."))
            else:
                self.root.after(0, lambda: messagebox.showwarning("Test Email Failed", f"Could not send test email: {msg}"))

        self.email.test_email(email, on_done=_on_done)

    def send_reset_otp(self):
        u = self.fu.get().strip()
        contact = self.fcontact.get().strip()
        if not u or not contact:
            messagebox.showwarning("Missing", "Enter Username and Email/Mobile first")
            return

        contact = self._normalize_contact(contact)
        is_email = "@" in contact
        if is_email and not valid_email(contact):
            messagebox.showerror("Email", "Enter valid email")
            return
        if not is_email and not valid_mobile(contact):
            messagebox.showerror("Mobile", "Enter valid 10 digit mobile number")
            return

        user = self.db.find_user_by_username_and_contact(u, contact)
        if not user:
            messagebox.showerror("Not Found", "No user found with that username and contact information.")
            return

        self.fcontact.set(contact)
        otp = generate_otp()
        self.reset_pending = otp

        if is_email:
            if self.email.is_enabled():
                def _on_done_reset(ok, msg):
                    if ok:
                        self.root.after(0, lambda: messagebox.showinfo("OTP", "OTP sent to your email. Please check your inbox."))
                    else:
                        self.root.after(0, lambda: messagebox.showwarning("OTP Failed", f"Could not send OTP email: {msg}\nFor testing, your OTP is: {otp}"))
                self.email.send_otp(contact, otp, on_done=_on_done_reset)
            else:
                messagebox.showinfo("OTP (Dev Mode)", f"Email sending is not configured.\nFor development/testing, your OTP is: {otp}")
        else:
            contact = self._clean_mobile(contact)
            self.fcontact.set(contact)

            ok, msg = self.sms.send_otp(contact, otp)
            if ok:
                messagebox.showinfo("OTP", "OTP sent to your mobile.")
            else:
                messagebox.showwarning("OTP Failed", f"Could not send OTP SMS: {msg}")

    def do_reset_password(self):
        if not self.reset_pending:
            messagebox.showwarning("OTP", "Send OTP first")
            return
        if self.fo.get().strip() != self.reset_pending:
            messagebox.showerror("OTP", "Wrong OTP")
            return
        new_pwd = self.fn.get().strip()
        if not new_pwd:
            messagebox.showwarning("Missing", "Enter new password")
            return

        contact = self._normalize_contact(self.fcontact.get())
        if "@" in contact and not valid_email(contact):
            messagebox.showerror("Email", "Enter valid email")
            return
        if "@" not in contact and not valid_mobile(contact):
            messagebox.showerror("Mobile", "Enter valid 10 digit mobile number")
            return

        try:
            self.db.reset_password(self.fu.get().strip(), contact, new_pwd)
            messagebox.showinfo("Success", "Password reset successfully. You can now login.")
            self.reset_pending = None
            self.fu.set(""); self.fcontact.set(""); self.fo.set(""); self.fn.set("")
        except Exception as e:
            messagebox.showerror("Error", str(e))
