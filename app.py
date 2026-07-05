import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from datetime import date, datetime
from style import *
from csv_importer import CSVImporter
from email_service import EmailService, load_config, save_config
from config import PENALTY_PER_DAY, ISSUE_DAYS, MAX_ISSUE_DAYS
from utils import money
from validators import valid_email
from qr_scanner import QRScanner

class LibraryApp(tk.Frame):
    def __init__(self, root, db, user):
        super().__init__(root, bg=SOFT)
        self.root = root
        self.db = db
        self.user = user
        self.email = EmailService()
        self.current_page = None
        self.pack(fill="both", expand=True)
        self.build_shell()
        self.show_dashboard()

    def build_shell(self):
        self.sidebar = tk.Frame(self, bg=SIDEBAR, width=245)
        self.sidebar.pack(side="left", fill="y")
        self.sidebar.pack_propagate(False)

        logo = tk.Frame(self.sidebar, bg=SIDEBAR)
        logo.pack(fill="x", pady=(24, 20), padx=16)
        tk.Label(logo, text="📚", bg=SIDEBAR, fg=ACCENT, font=("Segoe UI", 36)).pack(anchor="w")
        tk.Label(logo, text="Library SaaS", bg=SIDEBAR, fg=WHITE, font=("Segoe UI", 20, "bold")).pack(anchor="w")
        tk.Label(logo, text="School & College Edition", bg=SIDEBAR, fg="#94a3b8", font=FONT_SMALL).pack(anchor="w")

        self.nav_buttons = []
        for text, cmd in [
            ("🏠  Dashboard", self.show_dashboard),
            ("📘  Books / Import", self.show_books),
            ("👥  Members", self.show_members),
            ("🔁  Issue / Return", self.show_issue),
            ("📊  All Books Summary", self.show_books_summary),
            ("⚙️  Email Settings", self.show_email_settings),
        ]:
            b = ttk.Button(self.sidebar, text=text, style="Sidebar.TButton", command=cmd)
            b.pack(fill="x", padx=12, pady=4)
            self.nav_buttons.append(b)

        ttk.Button(self.sidebar, text="⛶  Exit Full Screen", style="Sidebar.TButton", command=lambda: self.root.attributes("-fullscreen", False)).pack(fill="x", padx=12, pady=(30, 4))
        ttk.Button(self.sidebar, text="❌  Exit System", style="Sidebar.TButton", command=self.root.destroy).pack(fill="x", padx=12, pady=4)

        self.main = tk.Frame(self, bg=SOFT)
        self.main.pack(side="left", fill="both", expand=True)

    def clear_main(self):
        for w in self.main.winfo_children():
            w.destroy()

    def _build_member_info(self, record):
        return {
            "name": record.get("name"),
            "email": (record.get("email") or "").strip(),
            "member_id": record.get("member_id"),
            "member_code": record.get("member_code"),
        }

    def _build_book_info(self, record):
        return {
            "title": record.get("title"),
            "isbn": record.get("isbn"),
        }

    def page_title(self, title, subtitle):
        head = tk.Frame(self.main, bg=SOFT)
        head.pack(fill="x", padx=24, pady=(20, 10))
        tk.Label(head, text=title, bg=SOFT, fg=TEXT, font=FONT_TITLE).pack(anchor="w")
        tk.Label(head, text=subtitle, bg=SOFT, fg=MUTED, font=FONT_BODY).pack(anchor="w")

    def card(self, parent, title=None):
        f = tk.Frame(parent, bg=CARD, highlightthickness=1, highlightbackground=BORDER)
        f.pack(fill="x", padx=24, pady=10)
        if title:
            tk.Label(f, text=title, bg=CARD, fg=TEXT, font=FONT_H1).pack(anchor="w", padx=18, pady=(16, 6))
        return f

    def stat_card(self, parent, title, value, icon, color):
        f = tk.Frame(parent, bg=CARD, highlightthickness=1, highlightbackground=BORDER)
        f.pack(side="left", fill="both", expand=True, padx=8, pady=8)
        tk.Label(f, text=icon, bg=CARD, fg=color, font=("Segoe UI", 28)).pack(anchor="w", padx=16, pady=(14, 0))
        tk.Label(f, text=str(value), bg=CARD, fg=TEXT, font=("Segoe UI", 24, "bold")).pack(anchor="w", padx=16)
        tk.Label(f, text=title, bg=CARD, fg=MUTED, font=FONT_BODY).pack(anchor="w", padx=16, pady=(0, 16))
        return f

    def show_dashboard(self):
        self.clear_main()
        self.page_title("Dashboard", "Fast overview of your full library system")
        s = self.db.stats()
        grid = tk.Frame(self.main, bg=SOFT)
        grid.pack(fill="x", padx=16)
        self.stat_card(grid, "Book Titles", s.get("titles", 0), "📚", ACCENT2)
        self.stat_card(grid, "Total Books", s["total_books"], "📦", ACCENT)
        self.stat_card(grid, "Available", s["available"], "✅", SUCCESS)
        self.stat_card(grid, "Issued", s["issued"], "🔁", DANGER)
        self.stat_card(grid, "Members", s["members"], "👥", ACCENT3)

        f = self.card(self.main, "Library Value")
        tk.Label(f, text=money(s["value"]), bg=CARD, fg=ACCENT2, font=("Segoe UI", 36, "bold")).pack(anchor="w", padx=18, pady=(0, 14))
        tk.Label(f, text="Use the All Books Summary button to see every book, total quantity, available quantity, and total price in one screen.", bg=CARD, fg=MUTED, font=FONT_BODY).pack(anchor="w", padx=18, pady=(0, 18))

    def show_books(self):
        self.clear_main()
        self.page_title("Books / CSV / Excel", "Add books manually or import CSV/Excel without duplicate ISBN crash")
        f = self.card(self.main, "Add Book")
        self.b_isbn = tk.StringVar(); self.b_title = tk.StringVar(); self.b_author = tk.StringVar(); self.b_cat = tk.StringVar(); self.b_qty = tk.StringVar(value="1"); self.b_price = tk.StringVar(value="0")
        row = tk.Frame(f, bg=CARD); row.pack(fill="x", padx=16, pady=8)
        for name, var in [("ISBN", self.b_isbn), ("Title *", self.b_title), ("Author", self.b_author), ("Category", self.b_cat), ("Qty", self.b_qty), ("Price", self.b_price)]:
            box = tk.Frame(row, bg=CARD); box.pack(side="left", padx=5, expand=True, fill="x")
            tk.Label(box, text=name, bg=CARD, fg=TEXT, font=FONT_SMALL).pack(anchor="w")
            ttk.Entry(box, textvariable=var).pack(fill="x")

        btns = tk.Frame(f, bg=CARD); btns.pack(fill="x", padx=16, pady=(8, 16))
        ttk.Button(btns, text="💾 Save Book", style="Accent.TButton", command=self.save_book).pack(side="left", padx=4)
        ttk.Button(btns, text="📥 Import CSV / Excel", style="Blue.TButton", command=self.import_file).pack(side="left", padx=4)
        ttk.Button(btns, text="📷 QR Camera", style="Green.TButton", command=self.scan_book_qr_camera).pack(side="left", padx=4)
        ttk.Button(btns, text="🖼 QR Image", style="Green.TButton", command=self.scan_book_qr_image).pack(side="left", padx=4)
        ttk.Button(btns, text="🌐 Scrape URL", style="Green.TButton", command=self.scrape_book_url_ui).pack(side="left", padx=4)
        ttk.Button(btns, text="📤 Export ALL Books Excel", style="Blue.TButton", command=self.export_all_books_excel).pack(side="left", padx=4)
        ttk.Button(btns, text="🚨 Delete ALL Books", style="Danger.TButton", command=self.delete_all_books_ui).pack(side="right", padx=4)
        ttk.Button(btns, text="🗑 Delete Selected", style="Danger.TButton", command=self.delete_selected_book).pack(side="right", padx=4)

        self.book_tree = ttk.Treeview(self.main, columns=("id", "isbn", "title", "author", "cat", "qty", "avail", "price"), show="headings")
        cols = [("id", 55), ("isbn", 130), ("title", 260), ("author", 170), ("cat", 130), ("qty", 80), ("avail", 90), ("price", 90)]
        for c, w in cols:
            self.book_tree.heading(c, text=c.upper())
            self.book_tree.column(c, width=w)
        self.book_tree.pack(fill="both", expand=True, padx=24, pady=10)
        self.refresh_books()

    def show_members(self):
        self.clear_main()
        self.page_title("Members", "Manage students, staff and library members")
        f = self.card(self.main, "Add Member")
        self.m_code = tk.StringVar(); self.m_name = tk.StringVar(); self.m_email = tk.StringVar(); self.m_mobile = tk.StringVar(); self.m_course = tk.StringVar()
        row = tk.Frame(f, bg=CARD); row.pack(fill="x", padx=16, pady=8)
        
        # Name field with auto-fill for existing members
        box = tk.Frame(row, bg=CARD); box.pack(side="left", padx=5, expand=True, fill="x")
        tk.Label(box, text="Name", bg=CARD, fg=TEXT, font=FONT_SMALL).pack(anchor="w")
        name_entry = ttk.Combobox(box, textvariable=self.m_name, state="normal")
        name_entry.pack(fill="x")
        name_entry.bind("<KeyRelease>", lambda e: self._autofill_member_by_name())
        
        # Other fields
        for name, var in [("Member ID", self.m_code), ("Email", self.m_email), ("Mobile", self.m_mobile), ("Course", self.m_course)]:
            box = tk.Frame(row, bg=CARD); box.pack(side="left", padx=5, expand=True, fill="x")
            tk.Label(box, text=name, bg=CARD, fg=TEXT, font=FONT_SMALL).pack(anchor="w")
            ttk.Entry(box, textvariable=var).pack(fill="x")
        btn_row = tk.Frame(f, bg=CARD)
        btn_row.pack(fill="x", padx=20, pady=(4, 16))
        ttk.Button(btn_row, text="💾 Save Member", style="Accent.TButton", command=self.save_member).pack(side="left")
        ttk.Button(btn_row, text="➕ New Member", style="Sidebar.TButton", command=self.clear_member_form).pack(side="left", padx=8)
        ttk.Button(btn_row, text="❌ Delete Selected", style="Sidebar.TButton", command=self.delete_selected_member).pack(side="left")

        self.member_tree = ttk.Treeview(self.main, columns=("id", "code", "name", "email", "mobile", "course"), show="headings")
        for c, w in [("id", 55), ("code", 110), ("name", 190), ("email", 240), ("mobile", 140), ("course", 160)]:
            self.member_tree.heading(c, text=c.upper()); self.member_tree.column(c, width=w)
        self.member_tree.pack(fill="both", expand=True, padx=24, pady=10)
        self.refresh_members()

    def show_issue(self):
        self.clear_main()
        self.page_title("Issue / Return", "Issue books, return books and send email notifications")
        f = self.card(self.main, "Issue Book")
        self.issue_book_id = tk.StringVar(); self.issue_member_id = tk.StringVar()
        self.issue_member_email = tk.StringVar(); self.issue_member_mobile = tk.StringVar()
        self.issue_member_name = tk.StringVar()
        self.issue_days = tk.StringVar(value=str(ISSUE_DAYS))
        row = tk.Frame(f, bg=CARD); row.pack(fill="x", padx=16, pady=10)
        
        # Book ID with auto-complete
        book_box = tk.Frame(row, bg=CARD); book_box.pack(side="left", padx=5, fill="x", expand=True)
        tk.Label(book_box, text="Book ID / ISBN", bg=CARD, fg=TEXT, font=FONT_SMALL).pack(anchor="w")
        book_entry = ttk.Combobox(book_box, textvariable=self.issue_book_id, state="normal")
        book_entry.pack(fill="x")
        book_entry.bind("<KeyRelease>", lambda e: self._autofill_book_dropdown())
        
        # Member ID with auto-complete
        member_box = tk.Frame(row, bg=CARD); member_box.pack(side="left", padx=5, fill="x", expand=True)
        tk.Label(member_box, text="Member ID / Code / Name", bg=CARD, fg=TEXT, font=FONT_SMALL).pack(anchor="w")
        member_entry = ttk.Combobox(member_box, textvariable=self.issue_member_id, state="normal")
        member_entry.pack(fill="x")
        member_entry.bind("<KeyRelease>", lambda e: self._autofill_member_dropdown())
        
        # Days input (allow custom loan days up to MAX_ISSUE_DAYS)
        days_box = tk.Frame(row, bg=CARD); days_box.pack(side="left", padx=5, fill="x")
        tk.Label(days_box, text=f"Days (max {MAX_ISSUE_DAYS})", bg=CARD, fg=TEXT, font=FONT_SMALL).pack(anchor="w")
        ttk.Entry(days_box, textvariable=self.issue_days).pack(fill="x")
        
        # Display member details (read-only fields that auto-fill)
        details_row = tk.Frame(f, bg=CARD); details_row.pack(fill="x", padx=16, pady=(8, 0))
        for name, var in [("Member Name", self.issue_member_name), ("Email", self.issue_member_email), ("Mobile", self.issue_member_mobile)]:
            box = tk.Frame(details_row, bg=CARD); box.pack(side="left", padx=5, expand=True, fill="x")
            tk.Label(box, text=name, bg=CARD, fg=TEXT, font=FONT_SMALL).pack(anchor="w")
            ttk.Entry(box, textvariable=var, state="readonly").pack(fill="x")
        
        btns = tk.Frame(f, bg=CARD); btns.pack(fill="x", padx=16, pady=(4, 16))
        ttk.Button(btns, text="📷 Scan Book QR", style="Green.TButton", command=self.scan_issue_qr_camera).pack(side="left", padx=4)
        ttk.Button(btns, text="🖼 Scan QR Image", style="Green.TButton", command=self.scan_issue_qr_image).pack(side="left", padx=4)
        ttk.Button(btns, text="✅ Issue + Email", style="Accent.TButton", command=self.issue_book).pack(side="left", padx=4)
        ttk.Button(btns, text="↩ Return Selected + Email/Penalty", style="Blue.TButton", command=self.return_selected).pack(side="left", padx=4)
        ttk.Button(btns, text="💳 Fake Pay Penalty", style="Green.TButton", command=self.pay_penalty_selected).pack(side="left", padx=4)
        ttk.Button(btns, text="🔔 Send Overdue Reminders", style="Accent.TButton", command=self.send_overdue_reminders).pack(side="left", padx=4)

        self.issue_tree = ttk.Treeview(self.main, columns=("issue", "book", "member", "email", "issue_date", "due", "penalty", "paid"), show="headings")
        for c, w in [("issue", 75), ("book", 260), ("member", 180), ("email", 240), ("issue_date", 110), ("due", 110), ("penalty", 110), ("paid", 70)]:
            self.issue_tree.heading(c, text=c.upper()); self.issue_tree.column(c, width=w)
        self.issue_tree.pack(fill="both", expand=True, padx=24, pady=10)
        self.refresh_issues()

    def _autofill_member_by_name(self):
        """Auto-fill member email, mobile, course when name is typed/selected"""
        try:
            name = self.m_name.get().strip()
            if not name or len(name) < 2:
                return
            members = self.db.list_members(name)
            if members:
                m = members[0]
                self.m_code.set(m.get("member_code", ""))
                self.m_email.set(m.get("email", ""))
                self.m_mobile.set(m.get("mobile", ""))
                self.m_course.set(m.get("course", ""))
        except Exception:
            pass

    def _autofill_member_dropdown(self):
        """Show member suggestions in dropdown and auto-fill details when selected"""
        try:
            query = self.issue_member_id.get().strip()
            if not query or len(query) < 1:
                return
            members = self.db.list_members(query)
            suggestions = [f"{m['member_code']} - {m['name']}" for m in members[:15]]
            if hasattr(self, 'issue_member_id'):
                # Update dropdown values
                widget = self.main.winfo_children()[-1] if self.main.winfo_children() else None
                if suggestions:
                    # Auto-fill if only one match
                    if len(members) == 1:
                        m = members[0]
                        self.issue_member_id.set(str(m["id"]))
                        self.issue_member_name.set(m.get("name", ""))
                        self.issue_member_email.set(m.get("email", ""))
                        self.issue_member_mobile.set(m.get("mobile", ""))
        except Exception:
            pass

    def _autofill_book_dropdown(self):
        """Show book suggestions in dropdown"""
        try:
            query = self.issue_book_id.get().strip()
            if not query or len(query) < 1:
                return
            books = self.db.list_books(query)
            if len(books) == 1:
                self.issue_book_id.set(str(books[0]["id"]))
        except Exception:
            pass

    def refresh_all(self):
        try:
            self.refresh_books(); self.refresh_members(); self.refresh_issues()
        except Exception:
            pass

    def refresh_books(self):
        if not hasattr(self, "book_tree"): return
        self.book_tree.delete(*self.book_tree.get_children())
        for b in self.db.list_books():
            self.book_tree.insert("", "end", values=(b["id"], b.get("isbn") or "", b["title"], b["author"], b["category"], b["quantity"], b["available"], b["price"]))

    def refresh_members(self):
        if not hasattr(self, "member_tree"): return
        self.member_tree.delete(*self.member_tree.get_children())
        for m in self.db.list_members():
            self.member_tree.insert("", "end", values=(m["id"], m["member_code"], m["name"], m["email"], m["mobile"], m["course"]))

    def refresh_issues(self):
        if not hasattr(self, "issue_tree"): return
        self.issue_tree.delete(*self.issue_tree.get_children())
        for i in self.db.active_issues():
            due = datetime.strptime(i["due_date"], "%Y-%m-%d").date()
            late = max(0, (date.today() - due).days)
            penalty = late * PENALTY_PER_DAY
            paid_status = "Yes" if bool(i.get("penalty_paid")) else "No"
            self.issue_tree.insert("", "end", values=(
                i["id"], i["title"], i["name"], i["email"], i["issue_date"], i["due_date"], f"₹{penalty}", paid_status
            ))

    def save_book(self):
        try:
            self.db.add_or_update_book(self.b_isbn.get(), self.b_title.get(), self.b_author.get(), self.b_cat.get(), self.b_qty.get(), self.b_price.get())
            self.refresh_books(); messagebox.showinfo("Saved", "Book saved successfully")
        except Exception as e:
            messagebox.showerror("Book Error", str(e))

    def import_file(self):
        fp = filedialog.askopenfilename(title="Select Books CSV or Excel", filetypes=[("CSV / Excel", "*.csv *.xlsx"), ("CSV Files", "*.csv"), ("Excel Files", "*.xlsx")])
        if not fp: return
        try:
            count, saved, skipped, updated, errors = CSVImporter(self.db).import_books(fp)
            self.refresh_books()
            msg = f"Imported rows: {count}\nUpdated duplicate ISBN: {updated}\nSkipped rows: {skipped}\nSaved copy: {saved}"
            if errors:
                msg += "\n\nFirst warnings:\n" + "\n".join(errors)
            messagebox.showinfo("Import Complete", msg)
        except Exception as e:
            messagebox.showerror("Import Error", str(e))

    def export_all_books_excel(self):
        try:
            path, rows, total_qty, total_value = CSVImporter(self.db).export_books_to_excel()
            messagebox.showinfo("Excel Export Done", f"All books exported successfully.\n\nRows: {rows}\nTotal Books: {total_qty}\nTotal Value: {money(total_value)}\n\nSaved at:\n{path}")
        except Exception as e:
            messagebox.showerror("Excel Export Error", str(e))

    def delete_selected_book(self):
        sel = self.book_tree.selection()
        if not sel:
            messagebox.showwarning("Select Book", "Please select a book from the list first.")
            return
        item = self.book_tree.item(sel[0])
        values = item["values"]
        book_id = int(values[0])
        book_title = values[2]

        if messagebox.askyesno("Confirm Delete", f"Are you sure you want to delete the book '{book_title}'?\nThis will also remove its historical issue records."):
            try:
                self.db.delete_book(book_id)
                self.refresh_books()
                messagebox.showinfo("Deleted", f"Book '{book_title}' has been deleted successfully.")
            except Exception as e:
                messagebox.showerror("Delete Error", str(e))

    def delete_all_books_ui(self):
        if not self.db.list_books():
            messagebox.showinfo("No Books", "There are no books in the library to delete.")
            return
            
        if messagebox.askyesno("Confirm Wipe", "⚠️ WARNING: Are you sure you want to delete ALL books and clear all active issues? This action cannot be undone!", icon="warning"):
            if messagebox.askyesno("Final Confirmation", "Are you absolutely sure you want to wipe all book and issue records from the database?"):
                try:
                    self.db.delete_all_books()
                    self.refresh_books()
                    messagebox.showinfo("Wiped", "All books and active issue records have been successfully deleted.")
                except Exception as e:
                    messagebox.showerror("Wipe Error", str(e))

    def show_books_summary(self):
        books = self.db.list_books()
        s = self.db.stats()
        win = tk.Toplevel(self.root)
        win.title("All Books Summary")
        win.geometry("1150x680")
        win.configure(bg=SOFT)
        tk.Label(win, text="📊 All Books Summary", bg=SOFT, fg=TEXT, font=FONT_TITLE).pack(anchor="w", padx=20, pady=(18, 4))
        txt = f"Titles: {s.get('titles', 0)}     Total Books: {s['total_books']}     Available: {s['available']}     Total Value: {money(s['value'])}"
        tk.Label(win, text=txt, bg=SOFT, fg=ACCENT2, font=("Segoe UI", 14, "bold")).pack(anchor="w", padx=20, pady=(0, 12))
        tree = ttk.Treeview(win, columns=("id", "isbn", "title", "author", "cat", "qty", "avail", "price", "value"), show="headings")
        for c, w in [("id", 55), ("isbn", 140), ("title", 280), ("author", 170), ("cat", 140), ("qty", 80), ("avail", 90), ("price", 90), ("value", 120)]:
            tree.heading(c, text=c.upper()); tree.column(c, width=w)
        tree.pack(fill="both", expand=True, padx=20, pady=10)
        for b in books:
            qty = int(b.get("quantity") or 0); price = float(b.get("price") or 0)
            tree.insert("", "end", values=(b["id"], b.get("isbn") or "", b["title"], b["author"], b["category"], qty, b["available"], money(price), money(qty * price)))
        ttk.Button(win, text="Export ALL Books Excel", style="Blue.TButton", command=self.export_all_books_excel).pack(anchor="e", padx=20, pady=12)

    def save_member(self):
        try:
            self.db.add_member(
                self.m_code.get().strip(),
                self.m_name.get().strip(),
                self.m_email.get().strip(),
                self.m_mobile.get().strip(),
                self.m_course.get().strip()
            )
            self.refresh_members()
            messagebox.showinfo("Saved", "Member saved successfully")
            member_email = self.m_email.get().strip()
            sender_email = str(self.email.config.get("sender_email", "")).strip()
            if member_email and valid_email(member_email):
                if self.email.is_enabled():
                    def _on_welcome_done(ok, msg):
                        if not ok:
                            self.root.after(0, lambda: messagebox.showwarning("Email Failed", f"Could not send welcome email: {msg}"))
                    self.email.welcome_email(
                        {
                            "name": self.m_name.get().strip(),
                            "email": member_email,
                            "member_code": self.m_code.get().strip()
                        },
                        on_done=_on_welcome_done
                    )
            elif member_email and self.email.is_enabled():
                self.root.after(0, lambda: messagebox.showwarning("Email", "Invalid member email address. Welcome email was skipped."))
        except Exception as e:
            messagebox.showerror("Member Error", str(e))

    def clear_member_form(self):
        self.m_code.set("")
        self.m_name.set("")
        self.m_email.set("")
        self.m_mobile.set("")
        self.m_course.set("")

    def delete_selected_member(self):
        sel = self.member_tree.selection()
        if not sel:
            messagebox.showwarning("Select", "Select a member to delete")
            return
        member_id = int(self.member_tree.item(sel[0])["values"][0])
        if not messagebox.askyesno("Confirm Delete", "Delete selected member? This cannot be undone."):
            return
        try:
            self.db.delete_member(member_id)
            self.refresh_members()
            self.clear_member_form()
            messagebox.showinfo("Deleted", "Member deleted successfully")
        except Exception as e:
            messagebox.showerror("Delete Error", str(e))

    def issue_book(self):
        try:
            bid_raw = (self.issue_book_id.get() or "").strip()
            mid_raw = (self.issue_member_id.get() or "").strip()
            if not bid_raw or not mid_raw:
                messagebox.showwarning("Missing", "Enter Book ID/ISBN and Member ID/Code first")
                return

            # Resolve book: accept numeric ID, ISBN, or title search
            book = None
            if bid_raw.isdigit():
                book = self.db.get_book(int(bid_raw))
            if not book:
                candidates = self.db.list_books(bid_raw)
                if candidates:
                    book = candidates[0]
            if not book:
                messagebox.showerror("Book Not Found", "Could not find a book with that ID/ISBN/title.")
                return

            # Resolve member: accept numeric ID or member code/name/email search
            member = None
            if mid_raw.isdigit():
                member = self.db.get_member(int(mid_raw))
            if not member:
                members = self.db.list_members(mid_raw)
                if members:
                    member = members[0]
            if not member:
                messagebox.showerror("Member Not Found", "Could not find a member with that ID/code/name/email.")
                return

            # read custom days input, enforce range 1..MAX_ISSUE_DAYS
            days_raw = (self.issue_days.get() or "").strip()
            try:
                days_val = int(days_raw) if days_raw else ISSUE_DAYS
            except Exception:
                messagebox.showwarning("Invalid", "Enter a valid number of days for the loan")
                return
            if days_val < 1 or days_val > MAX_ISSUE_DAYS:
                messagebox.showwarning("Invalid", f"Days must be between 1 and {MAX_ISSUE_DAYS}")
                return

            issue_id, due = self.db.issue_book(int(book["id"]), int(member["id"]), days_val)
            try:
                member_email = (member.get("email") or "").strip()
                if member_email and valid_email(member_email) and self.email.is_enabled():
                    def _on_email_done(ok, msg):
                        if not ok:
                            self.root.after(0, lambda: messagebox.showwarning("Email Failed", f"Could not send issuance email: {msg}"))
                    self.email.issue_email({"name": member.get("name"), "email": member_email}, book, due, on_done=_on_email_done)
                elif member_email and not valid_email(member_email) and self.email.is_enabled():
                    self.root.after(0, lambda: messagebox.showwarning("Email", "Member has an invalid email address. Issue notification was skipped."))
            except Exception:
                pass
            self.refresh_issues()
            messagebox.showinfo("Issued", f"Book issued successfully. Due date: {due}")
        except ValueError as e:
            messagebox.showerror("Issue Error", str(e))
        except Exception as e:
            messagebox.showerror("Issue Error", str(e))

    def return_selected(self):
        selection = self.issue_tree.selection()
        if not selection:
            messagebox.showwarning("Select", "Select issued record first")
            return

        issue_id = int(self.issue_tree.item(selection[0])["values"][0])
        issue = next((item for item in self.db.active_issues() if item["id"] == issue_id), None)
        if not issue:
            return

        due_date = datetime.strptime(issue["due_date"], "%Y-%m-%d").date()
        late_days = max(0, (date.today() - due_date).days)
        penalty = late_days * PENALTY_PER_DAY

        try:
            self.db.return_book(issue_id, penalty)

            member = self._build_member_info(issue)
            book = self._build_book_info(issue)

            if member["email"] and valid_email(member["email"]) and self.email.is_enabled():
                def _on_email_done(ok, msg):
                    if not ok:
                        self.root.after(0, lambda: messagebox.showwarning("Email Failed", f"Could not send return email: {msg}"))

                if penalty > 0 and not bool(issue.get("penalty_paid")):
                    self.email.penalty_paid_email(member, book, late_days, penalty, on_done=_on_email_done)

                if self.db.active_issue_count_for_member(issue["member_id"]) == 0:
                    self.email.last_return_email(member, book, penalty, on_done=_on_email_done)
                else:
                    self.email.return_email(member, book, penalty, on_done=_on_email_done)

            elif self.email.is_enabled():
                self.root.after(0, lambda: messagebox.showwarning("Email", "Member has an invalid email address. Return notification was skipped."))

            self.refresh_issues()
            messagebox.showinfo("Returned", f"Returned successfully. Penalty: ₹{penalty}")

        except Exception as e:
            messagebox.showerror("Return Error", str(e))

    def pay_penalty_selected(self):
        selection = self.issue_tree.selection()
        if not selection:
            messagebox.showwarning("Select", "Select an issued record first")
            return

        issue_id = int(self.issue_tree.item(selection[0])["values"][0])
        issue = self.db.get_issue_details(issue_id)
        if not issue:
            messagebox.showerror("Error", "Selected issue record was not found.")
            return

        due_date = datetime.strptime(issue["due_date"], "%Y-%m-%d").date()
        late_days = max(0, (date.today() - due_date).days)
        penalty = late_days * PENALTY_PER_DAY

        if penalty <= 0:
            messagebox.showinfo("No Penalty", "Selected book is not overdue, so there is no penalty to pay.")
            return

        if bool(issue.get("penalty_paid")):
            messagebox.showinfo("Already Paid", "Penalty for this issue has already been recorded as paid.")
            return

        if not messagebox.askyesno(
            "Fake Payment",
            f"Record a fake penalty payment of ₹{penalty} for {issue.get('name')}?",
        ):
            return

        try:
            self.db.mark_penalty_paid(issue_id, penalty)

            member = self._build_member_info(issue)
            book = self._build_book_info(issue)

            if member["email"] and valid_email(member["email"]) and self.email.is_enabled():
                self.email.penalty_payment_received_email(member, book, late_days, penalty)

            self.refresh_issues()
            messagebox.showinfo("Payment Recorded", f"Fake payment of ₹{penalty} has been recorded.")

        except Exception as e:
            messagebox.showerror("Payment Error", str(e))

    def send_overdue_reminders(self):
        if not self.email.is_enabled():
            messagebox.showwarning("Email", "Email sending is disabled. Please configure and enable it under Email Settings.")
            return

        issues = self.db.overdue_issues()
        if not issues:
            messagebox.showinfo("Overdue Reminders", "No overdue issued books found.")
            return

        sent = 0
        for r in issues:
            member_email = (r.get("email") or "").strip()
            if not member_email or not valid_email(member_email):
                continue
            late = max(0, (date.today() - datetime.strptime(r["due_date"], "%Y-%m-%d").date()).days)
            penalty = late * PENALTY_PER_DAY
            m = {
                "name": r["name"],
                "email": member_email,
                "member_id": r.get("member_id"),
                "member_code": r.get("member_code"),
            }
            b = {"title": r["title"], "isbn": r.get("isbn")}
            self.email.overdue_email(m, b, late, penalty)
            sent += 1

        messagebox.showinfo("Overdue Reminders", f"Sent overdue penalty reminder emails for {sent} member(s).")

    def apply_qr_to_book_form(self, data):
        if not data: return
        self.b_isbn.set(data.get("isbn", ""))
        if data.get("title"): self.b_title.set(data.get("title", ""))
        if data.get("author"): self.b_author.set(data.get("author", ""))
        if data.get("category"): self.b_cat.set(data.get("category", ""))
        self.b_qty.set(data.get("quantity", "1"))
        self.b_price.set(data.get("price", "0"))
        messagebox.showinfo("QR Scanned", "QR data filled in the book form.")

    def scan_book_qr_camera(self):
        self.apply_qr_to_book_form(QRScanner.scan_from_webcam())

    def scan_book_qr_image(self):
        self.apply_qr_to_book_form(QRScanner.scan_from_image())

    def scrape_book_url_ui(self):
        from tkinter import simpledialog
        url = simpledialog.askstring(
            "Scrape Book URL", 
            "Enter Book Page URL:", 
            initialvalue="https://books.toscrape.com/catalogue/a-light-in-the-attic_1000/index.html", 
            parent=self
        )
        if not url:
            return
        
        try:
            from faching import get_book_details
            book_info = get_book_details(url)
            if book_info:
                # Extract clean numeric value for price
                raw_price = book_info.get("price", "0")
                price_str = "".join([c for c in raw_price if c.isdigit() or c == '.'])
                if not price_str:
                    price_str = "0"
                
                # Fill the book form
                self.b_isbn.set(book_info.get("upc", ""))
                self.b_title.set(book_info.get("title", ""))
                self.b_author.set("Unknown")  # Author not available on books.toscrape.com
                self.b_cat.set(book_info.get("category", "Default"))
                self.b_qty.set("1")
                self.b_price.set(price_str)
                messagebox.showinfo("Success", f"Book data scraped successfully!\nCategory: {book_info.get('category')}")
            else:
                messagebox.showerror("Error", "Could not scrape book details from URL.")
        except Exception as e:
            messagebox.showerror("Scrape Error", str(e))

    def apply_qr_to_issue_form(self, data):
        if not data: return
        raw = data.get("isbn") or data.get("raw") or ""
        book_id = None
        if str(raw).isdigit() and self.db.get_book(int(raw)):
            book_id = str(raw)
        else:
            for b in self.db.list_books(raw):
                if str(b.get("isbn") or "") == str(raw) or str(raw).lower() in str(b.get("title") or "").lower():
                    book_id = str(b["id"]); break
        if book_id:
            self.issue_book_id.set(book_id)
            messagebox.showinfo("QR Scanned", f"Book ID filled: {book_id}")
        else:
            messagebox.showwarning("Book Not Found", "QR scanned, but matching book was not found.")

    def scan_issue_qr_camera(self):
        self.apply_qr_to_issue_form(QRScanner.scan_from_webcam())

    def scan_issue_qr_image(self):
        self.apply_qr_to_issue_form(QRScanner.scan_from_image())

    def show_email_settings(self):
        self.clear_main()
        self.page_title("Email Settings", "Configure Gmail SMTP credentials for sending OTPs and notifications")
        
        cfg = load_config()
        
        f = self.card(self.main, "SMTP Credentials & Configuration")
        
        self.email_enabled = tk.BooleanVar(value=cfg.get("enabled", False))
        self.email_server = tk.StringVar(value=cfg.get("smtp_server", "smtp.gmail.com"))
        self.email_port = tk.StringVar(value=str(cfg.get("smtp_port", 587)))
        self.email_sender = tk.StringVar(value=cfg.get("sender_email", ""))
        self.email_password = tk.StringVar(value=cfg.get("app_password", ""))
        self.email_sender_name = tk.StringVar(value=cfg.get("sender_name", "Library System"))
        
        ttk.Checkbutton(f, text="Enable Email Sending", variable=self.email_enabled).pack(anchor="w", padx=18, pady=(0, 10))
        
        fields = [
            ("Sender Email (Gmail)", self.email_sender),
            ("App Password (16-char)", self.email_password),
            ("Sender Name (Display)", self.email_sender_name),
            ("SMTP Server", self.email_server),
            ("SMTP Port", self.email_port)
        ]
        
        for name, var in fields:
            box = tk.Frame(f, bg=CARD)
            box.pack(fill="x", padx=18, pady=4)
            tk.Label(box, text=name, bg=CARD, fg=TEXT, font=FONT_SMALL, width=22, anchor="w").pack(side="left")
            entry = ttk.Entry(box, textvariable=var, width=40)
            entry.pack(side="left", fill="x", expand=True)
            if "Password" in name:
                entry.config(show="*")
                var_show = tk.BooleanVar(value=False)
                cb = ttk.Checkbutton(box, text="Show", variable=var_show, command=lambda e=entry, v=var_show: self._toggle_show(e, v))
                cb.pack(side="left", padx=(8, 0))
                
        btn_frame = tk.Frame(f, bg=CARD)
        btn_frame.pack(fill="x", padx=18, pady=16)
        
        def save_settings():
            new_cfg = {
                "enabled": self.email_enabled.get(),
                "smtp_server": self.email_server.get().strip(),
                "smtp_port": int(self.email_port.get().strip()) if self.email_port.get().strip().isdigit() else 587,
                "sender_email": self.email_sender.get().strip(),
                "app_password": self.email_password.get(),
                "sender_name": self.email_sender_name.get().strip()
            }
            save_config(new_cfg)
            self.email.config = new_cfg
            messagebox.showinfo("Saved", "Email configuration saved successfully.")
            
        def test_settings():
            recipient = self.email_sender.get().strip()
            if not recipient:
                messagebox.showwarning("Test Connection", "Please input Sender Email to test SMTP credentials.")
                return
            
            test_cfg = {
                "enabled": True,
                "smtp_server": self.email_server.get().strip(),
                "smtp_port": int(self.email_port.get().strip()) if self.email_port.get().strip().isdigit() else 587,
                "sender_email": self.email_sender.get().strip(),
                "app_password": self.email_password.get(),
                "sender_name": self.email_sender_name.get().strip()
            }
            
            old_cfg = self.email.config
            self.email.config = test_cfg
            
            def _on_test_done(ok, msg):
                self.email.config = old_cfg
                if ok:
                    self.root.after(0, lambda: messagebox.showinfo("SMTP Connection Success", "Connection and credentials verified! Test email sent successfully."))
                else:
                    self.root.after(0, lambda: messagebox.showerror("SMTP Connection Failed", f"Connection failed:\n{msg}"))
                    
            self.email.test_email(recipient, on_done=_on_test_done)
            
        ttk.Button(btn_frame, text="💾 Save Settings", style="Accent.TButton", command=save_settings).pack(side="left")
        ttk.Button(btn_frame, text="🔌 Test Connection", style="Blue.TButton", command=test_settings).pack(side="left", padx=8)
