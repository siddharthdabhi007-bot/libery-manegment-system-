from tkinter import ttk
from style import ACCENT, ACCENT2, ACCENT3, SIDEBAR, CARD, TEXT, MUTED, BORDER

def setup_ttk():
    s = ttk.Style()
    try:
        s.theme_use("clam")
    except Exception:
        pass

    s.configure("TEntry", padding=8, fieldbackground="white", bordercolor=BORDER)
    s.configure("TCombobox", padding=8)

    s.configure("Accent.TButton", font=("Segoe UI", 10, "bold"), padding=(12, 9), background=ACCENT, foreground="white", borderwidth=0)
    s.map("Accent.TButton", background=[("active", "#d97706")])

    s.configure("Blue.TButton", font=("Segoe UI", 10, "bold"), padding=(12, 9), background=ACCENT2, foreground="white", borderwidth=0)
    s.map("Blue.TButton", background=[("active", "#1d4ed8")])

    s.configure("Green.TButton", font=("Segoe UI", 10, "bold"), padding=(12, 9), background=ACCENT3, foreground="white", borderwidth=0)
    s.map("Green.TButton", background=[("active", "#059669")])

    s.configure("Danger.TButton", font=("Segoe UI", 10, "bold"), padding=(12, 9), background="#dc2626", foreground="white", borderwidth=0)
    s.map("Danger.TButton", background=[("active", "#b91c1c")])

    s.configure("Sidebar.TButton", font=("Segoe UI", 11, "bold"), padding=(14, 12), background=SIDEBAR, foreground="white", borderwidth=0, anchor="w")
    s.map("Sidebar.TButton", background=[("active", "#1e293b")])

    s.configure("Treeview", font=("Segoe UI", 10), rowheight=30, background="white", fieldbackground="white", foreground=TEXT, bordercolor=BORDER)
    s.configure("Treeview.Heading", font=("Segoe UI", 10, "bold"), background="#e5e7eb", foreground=TEXT, padding=8)
    s.map("Treeview", background=[("selected", ACCENT2)], foreground=[("selected", "white")])
