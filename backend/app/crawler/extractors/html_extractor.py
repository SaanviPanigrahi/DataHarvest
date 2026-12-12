
from urllib.parse import urljoin

from bs4 import BeautifulSoup


def extract_html_data(html: str, page_url: str) -> dict:
    """
    Extract useful information from an HTML webpage.

    Args:
        html: HTML source of the webpage.
        page_url: Original webpage URL.

    Returns:
        A dictionary containing extracted information.
    """

    soup = BeautifulSoup(html, "html.parser")

    # Extract page title
    title = ""
    if soup.title:
        title = soup.title.get_text(strip=True)

    # Extract headings
    headings = [
        heading.get_text(" ", strip=True)
        for heading in soup.find_all(["h1", "h2", "h3"])
    ]

    # Extract links and convert relative URLs to absolute URLs
    links = []

    for anchor in soup.find_all("a", href=True):
        links.append({
            "text": anchor.get_text(" ", strip=True),
            "url": urljoin(page_url, anchor["href"])
        })

    # Remove unnecessary elements before extracting visible page text
    for element in soup(["script", "style", "noscript"]):
        element.decompose()

    page_text = soup.get_text(" ", strip=True)

    return {
        "url": page_url,
        "title": title,
        "headings": headings,
        "links": links,
        "text": page_text,
    }
