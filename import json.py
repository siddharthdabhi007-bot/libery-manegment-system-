import json
from pathlib import Path

DATA_PATH = Path(__file__).with_name("all_books.json")

# Load scraped data from a JSON file produced by your scraper.
# If the JSON file doesn't exist yet, generate it by running `all.py`.
if not DATA_PATH.exists():
    import runpy

    ns = runpy.run_path(str(Path(__file__).with_name("all.py")))
    scraped_books = ns.get("all_books", {})

    with DATA_PATH.open("w", encoding="utf-8") as f:
        json.dump(scraped_books, f, ensure_ascii=False, indent=2)

with DATA_PATH.open("r", encoding="utf-8") as f:
    data = json.load(f)

print(json.dumps(data, indent=4, ensure_ascii=False))
