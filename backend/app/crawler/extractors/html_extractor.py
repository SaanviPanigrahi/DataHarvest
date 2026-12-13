
from urllib.parse import urljoin

from bs4 import BeautifulSoup


def extract_html_data(
    html: str,
    page_url: str,
    extraction_rules: dict[str, str] | None = None,
) -> dict:
    """
    Extract standard webpage information and optional
    custom fields using CSS selectors.
    """

    soup = BeautifulSoup(html, "html.parser")

    # Extract the webpage title.
    title = ""
    if soup.title:
        title = soup.title.get_text(strip=True)

    # Extract headings.
    headings = [
        heading.get_text(" ", strip=True)
        for heading in soup.find_all(["h1", "h2", "h3"])
    ]

    # Extract links and convert relative URLs to absolute URLs.
    links = []

    for anchor in soup.find_all("a", href=True):
        links.append({
            "text": anchor.get_text(" ", strip=True),
            "url": urljoin(page_url, anchor["href"]),
        })

    # Remove unnecessary elements before extracting page text
    # and configured fields.
    for element in soup(["script", "style", "noscript"]):
        element.decompose()

    page_text = soup.get_text(" ", strip=True)

    # Extract custom fields using configured CSS selectors.
    custom_fields = {}

    if extraction_rules:
        for field_name, selector in extraction_rules.items():
            if not field_name.strip() or not selector.strip():
                raise ValueError(
                    "Extraction field names and CSS selectors cannot be empty."
                )

            matching_elements = soup.select(selector)

            custom_fields[field_name] = [
                element.get_text(" ", strip=True)
                for element in matching_elements
            ]

    return {
        "url": page_url,
        "title": title,
        "headings": headings,
        "links": links,
        "text": page_text,
        "custom_fields": custom_fields,
    }
