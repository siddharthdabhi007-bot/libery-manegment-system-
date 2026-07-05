def import_books(self, file_path):
    ensure_dirs()

    src = Path(file_path)

    if not src.exists():
        raise ValueError("CSV file not found")

    if src.suffix.lower() != ".csv":
        raise ValueError("Please select a CSV file")

    saved = Path("data/imports") / (
        f"{src.stem}_{now_str().replace(':','-').replace(' ','_')}.csv"
    )

    shutil.copy2(src, saved)

    count = 0

    with open(saved, "r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)

        for row in reader:

            row = {
                str(k).strip().lower(): str(v).strip()
                for k, v in row.items()
                if k
            }

            title = (
                row.get("title")
                or row.get("book title")
                or row.get("book_name")
                or row.get("book name")
                or row.get("name")
            )

            if not title:
                continue

            isbn = (
                row.get("isbn")
                or row.get("book id")
                or row.get("bookid")
                or ""
            )

            author = (
                row.get("author")
                or row.get("writer")
                or ""
            )

            category = (
                row.get("category")
                or row.get("subject")
                or row.get("genre")
                or ""
            )

            quantity = (
                row.get("quantity")
                or row.get("qty")
                or row.get("stock")
                or 1
            )

            price = (
                row.get("price")
                or row.get("amount")
                or row.get("cost")
                or 0
            )

            self.db.add_or_update_book(
                isbn,
                title,
                author,
                category,
                quantity,
                price
            )

            count += 1

    self.db.save_import_log(
        str(src),
        str(saved),
        count
    )

    return count, str(saved)