Library Management System SaaS - Python Only
============================================

Run:
    python main.py

Default login:
    Username: admin
    Password: admin123

NEW FIXES IN THIS VERSION
-------------------------
1) CSV import fixed.
2) Excel .xlsx import added.
3) Duplicate ISBN no longer crashes the app.
   If the same ISBN is imported again, the system updates the old book and adds quantity.
4) Empty ISBN no longer causes UNIQUE constraint failed error.
5) Export ALL books to Excel now exports every book, total quantity, available quantity and total value.
6) New modern sidebar dashboard design.
7) QR scanner buttons available in Books and Issue/Return page.
8) All Books Summary button shows every book in one screen.

CSV / Excel Header Format
-------------------------
Use these column names in CSV or Excel:
    ISBN, Title, Author, Category, Quantity, Price

Other supported names:
    Book Title, Book Name, Name
    Book ID, Book Code, Accession No
    Writer
    Cat, Subject, Genre, Department
    Qty, Stock, Copies
    Amount, Cost, MRP, Value

Install full requirements:
    pip install -r requirements.txt

If QR camera gives pyzbar/zbar error on Windows:
    The app still works without QR.
    Install zbar DLL or use QR image scanning after installing dependencies.

Email setup:
    Open email_config.json and set enabled true, sender email and app password.
