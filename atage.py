import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin

# START URL
page_url = "https://books.toscrape.com/catalogue/category/books_1/index.html"

# LINKS LIST
all_links = []

while True:

    response = requests.get(page_url)
    soup = BeautifulSoup(response.text, "html.parser")

    # FIND BOOKS
    books = soup.find_all("article", class_="product_pod")

    for book in books:

        # FIND LINK
        href = book.find("h3").find("a")["href"]

        # FULL URL
        full_url = urljoin(page_url, href)

        # ADD TO LIST
        all_links.append(full_url)

    # NEXT PAGE
    next_button = soup.find("li", class_="next")

    if next_button:

        next_page = next_button.find("a")["href"]

        page_url = urljoin(page_url, next_page)

    else:
        break



print(all_links)