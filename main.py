import tkinter as tk
from database import DatabaseManager
from widgets import setup_ttk
from login import LoginWindow
from app import LibraryApp
from config import APP_NAME
from utils import ensure_dirs

def main():
    ensure_dirs(); db=DatabaseManager(); root=tk.Tk(); root.title(APP_NAME); root.attributes('-fullscreen', True); setup_ttk()
    def open_app(user): LibraryApp(root,db,user)
    LoginWindow(root,db,open_app); root.mainloop()
if __name__=='__main__': main()
