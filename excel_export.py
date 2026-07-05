# excel_export.py

from openpyxl import Workbook


def export_all_books(db, file_name="all_books.xlsx"):

    wb = Workbook()
    ws = wb.active

    ws.title = "Books" # type: ignore

    ws.append([ # type: ignore
        "Book ID",
        "Title",
        "Author",
        "Category",
        "Quantity",
        "Price"
    ])

    books = db.get_all_books()

    total_books = 0
    total_price = 0

    for book in books:

        ws.append([ # type: ignore
            book[0],
            book[1],
            book[2],
            book[3],
            book[4],
            book[5]
        ])

        total_books += int(book[4])
        total_price += float(book[5]) * int(book[4])

    ws.append([]) # type: ignore
    ws.append(["TOTAL BOOKS", total_books]) # type: ignore
    ws.append(["TOTAL VALUE", total_price]) # type: ignore

    wb.save(file_name)

    return file_name