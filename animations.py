import random
import math
from style import BG, ACCENT, ACCENT2, WHITE


class LibraryAnimation:
    """
    Modern animated library background for Tkinter Canvas.

    Use:
        canvas = Canvas(root, highlightthickness=0)
        canvas.pack(fill="both", expand=True)
        LibraryAnimation(canvas)
    """

    def __init__(self, canvas):
        self.canvas = canvas
        self.items = []
        self.stars = []
        self.books = []
        self.tick = 0
        self.setup()

    def setup(self):
        self.canvas.update_idletasks()
        w = max(self.canvas.winfo_width(), self.canvas.winfo_screenwidth())
        h = max(self.canvas.winfo_height(), self.canvas.winfo_screenheight())

        # Dark gradient background
        self.canvas.create_rectangle(0, 0, w, h, fill="#0c1120", outline="")
        self.canvas.create_oval(-250, -250, 400, 400, fill="#111928", outline="")
        self.canvas.create_oval(w - 400, h - 400, w + 250, h + 250, fill="#111928", outline="")
        self.canvas.create_rectangle(0, int(h * 0.18), w, int(h * 0.84), fill="#0a1022", outline="")

        # Soft horizontal bars
        bar_colors = [ACCENT, ACCENT2, "#22c55e", "#f97316", "#a855f7", "#38bdf8"]
        for i in range(14):
            x = random.randint(-80, w + 80)
            y = random.randint(80, h - 80)
            bw = random.randint(120, 220)
            color = random.choice(bar_colors)
            item = self.canvas.create_rectangle(x, y, x + bw, y + 2, fill=color, outline="", stipple="gray50")
            self.items.append(("line", item, x, y, bw, 2, random.random() * 6.28))

        # Floating orb glow points
        for i in range(30):
            x = random.randint(40, w - 40)
            y = random.randint(40, h - 40)
            r = random.choice([2, 3, 4, 5])
            color = random.choice(["#60a5fa", "#38bdf8", "#7c3aed", "#22c55e", "#fb7185"])
            item = self.canvas.create_oval(x, y, x + r, y + r, fill=color, outline="")
            self.stars.append((item, x, y, r, random.random() * 6.28))

        # Subtle floating orbs
        for i in range(12):
            x = random.randint(60, w - 120)
            y = random.randint(60, h - 120)
            r = random.randint(24, 42)
            color = random.choice(["#1e293b", "#111827", "#0f172a"])
            item = self.canvas.create_oval(x, y, x + r, y + r, fill=color, outline="")
            self.books.append((item, x, y, r, r, random.random() * 6.28))

        # Moving glow band
        self.glow = self.canvas.create_rectangle(
            int(w * 0.25), int(h * 0.1), int(w * 0.26), int(h * 0.45),
            fill=ACCENT2, outline=""
        )

        self.animate()

    def animate(self):
        self.tick += 0.055

        # Bars floating animation
        for _, item, x, y, bw, bh, phase in self.items:
            dy = math.sin(self.tick + phase) * 9
            dx = math.cos(self.tick * 0.7 + phase) * 3
            self.canvas.coords(item, x + dx, y + dy, x + bw + dx, y + bh + dy)

        # Star pulsing animation
        for item, x, y, r, phase in self.stars:
            glow = 1 + abs(math.sin(self.tick + phase)) * 2
            self.canvas.coords(item, x, y, x + r + glow, y + r + glow)

        # Books small wave
        for item, x, y, bw, bh, phase in self.books:
            dy = math.sin(self.tick * 1.4 + phase) * 2
            self.canvas.coords(item, x, y + dy, x + bw, y + bh + dy)

        # Moving vertical blue line
        gy = 130 + (math.sin(self.tick) + 1) * 220
        x1, _, x2, _ = self.canvas.coords(self.glow)
        self.canvas.coords(self.glow, x1, gy, x2, gy + 130)

        self.canvas.after(35, self.animate)
