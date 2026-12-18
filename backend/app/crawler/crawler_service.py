
import asyncio

from app.crawler.fetcher import fetch_html
from app.crawler.extractors.html_extractor import extract_html_data
from app.crawler.url_validator import validate_url
from app.crawler.robots_checker import check_robots_allowed
from app.crawler.playwright_fetcher import fetch_rendered_html


def crawl_page(
    url: str,
    extraction_rules: dict[str, str] | None = None,
    mode: str = "static",
) -> dict:
    """
    Crawl a website using either static or dynamic crawling.

    static:
        Fetches the original HTML using the safe HTTP fetcher.

    dynamic:
        Uses Playwright to render JavaScript before extracting HTML.
    """

    # Step 1: Validate the requested crawling mode.
    if mode not in ("static", "dynamic"):
        raise ValueError(
            "Invalid crawling mode. Choose 'static' or 'dynamic'."
        )

    # Step 2: Static crawling.
    if mode == "static":

        validate_url(url)

        if not check_robots_allowed(url):
            raise PermissionError(
                "Crawling is not allowed by robots.txt or its rules "
                "could not be checked."
            )

        html = fetch_html(url)

    # Step 3: Dynamic crawling.
    else:
        html = asyncio.run(
            fetch_rendered_html(url)
        )

    # Step 4: Extract information using the same HTML extractor.
    extracted_data = extract_html_data(
        html,
        url,
        extraction_rules,
    )

    return extracted_data
