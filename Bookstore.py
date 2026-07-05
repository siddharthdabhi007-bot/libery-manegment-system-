import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin

page_url = "https://books.toscrape.com/catalogue/page-1.html"

# One Big Dictionary
all_books = {}

book_number = 1

while True:

    response = requests.get(page_url)

    if response.status_code != 200:
        print("Page not found")
        break

    soup = BeautifulSoup(response.text, "html.parser")

    books = soup.select("article.product_pod h3 a")

    for book in books:

        # Book Link
        book_link = urljoin(page_url,book["href"])  # type: ignore

        # Open Book Page
        book_response = requests.get(book_link)
        book_soup = BeautifulSoup(book_response.text, "html.parser")

        # Single Book Dictionary
        book_data = {
            "title": book_soup.find("h1").text, # type: ignore
            "price": book_soup.find("p", class_="price_color").text, # type: ignore
            "availability": book_soup.find(
                "p",
                class_="instock availability"
            ).text.strip(), # type: ignore
        }

        # Description
        description_tag = book_soup.find(
            "div",
            id="product_description"
        )

        if description_tag:
            book_data["description"] = (
                description_tag.find_next("p").text # type: ignore
            )

        # Table Data
        table = book_soup.find(
            "table",
            class_="table table-striped"
        )

        for row in table.find_all("tr"): # type: ignore
            key = row.find("th").text # type: ignore
            value = row.find("td").text # type: ignore
            book_data[key] = value

        # Add in One Dictionary
        all_books[f"book_{book_number}"] = book_data

        print(f"Scraped Book {book_number}")

        book_number += 1

    # Next Page
    next_btn = soup.find("li", class_="next")

    if next_btn:
        next_link = next_btn.find("a")["href"] # type: ignore
        page_url = urljoin(page_url, next_link) # type: ignore
    else:
        break

# Print Full Dictionary
print(all_books)