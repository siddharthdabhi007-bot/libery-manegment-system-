How to use:

1. Replace your old animations.py with this new animations.py.
2. Make sure style.py is in the same project folder.
3. In your login/auth page, use it like this:

from animations import LibraryAnimation

canvas = Canvas(root, highlightthickness=0)
canvas.pack(fill="both", expand=True)
LibraryAnimation(canvas)

This version adds:
- Modern split background
- Floating books animation
- Glowing moving line
- Login card design
- Animated shelf/books
- Smooth glowing dots
