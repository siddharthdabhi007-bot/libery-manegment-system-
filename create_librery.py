import requests
from bs4 import BeautifulSoup

url = "https://books.toscrape.com/catalogue/its-only-the-himalayas_981/index.html"

response = requests.get(url)
soup = BeautifulSoup(response.text, "html.parser")

# Dictionary format
book_data = {
    "title": soup.find("h1").text, # type: ignore
    "price": soup.find("p", class_="price_color").text, # type: ignore
    "availability": soup.find("p", class_="instock availability").text.strip(), # type: ignore
}

# Description
description_tag = soup.find("div", id="product_description")

if description_tag:
    book_data["description"] = description_tag.find_next("p").text # type: ignore

# Product table data
table = soup.find("table", class_="table table-striped")

for row in table.find_all("tr"): # type: ignore
    key = row.find("th").text # type: ignore
    value = row.find("td").text # type: ignore
    book_data[key] = value

# Print Dictionary
print(book_data)