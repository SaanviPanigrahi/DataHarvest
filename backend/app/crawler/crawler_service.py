
from app.crawler.fetcher import fetch_html
from app.crawler.extractors.html_extractor import extract_html_data
from app.crawler.url_validator import validate_url
from app.crawler.robots_checker import check_robots_allowed


def crawl_page(url: str) -> dict:
    # Step 1: Validate the submitted URL.
    validate_url(url)

    # Step 2: Check whether robots.txt permits crawling.
    if not check_robots_allowed(url):
        raise PermissionError(
            "Crawling is not allowed by robots.txt or its rules could not be checked."
        )

    # Step 3: Fetch the page only after both checks pass.
    html = fetch_html(url)

    # Step 4: Extract useful information from the HTML.
    extracted_data = extract_html_data(html, url)

    return extracted_data
