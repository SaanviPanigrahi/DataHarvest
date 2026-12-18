
from urllib.parse import urlsplit

from playwright.async_api import async_playwright

from app.crawler.url_validator import validate_url
from app.crawler.robots_checker import check_robots_allowed


MAX_HTML_SIZE = 5 * 1024 * 1024
DEFAULT_TIMEOUT_MS = 30000


def get_origin(url: str) -> tuple[str, str, int]:
    """Return the scheme, hostname and effective port of a URL."""

    parsed = urlsplit(url)

    scheme = parsed.scheme.lower()
    hostname = (parsed.hostname or "").lower()

    port = parsed.port

    if port is None:
        port = 443 if scheme == "https" else 80

    return scheme, hostname, port


async def fetch_rendered_html(
    url: str,
    timeout_ms: int = DEFAULT_TIMEOUT_MS,
) -> str:
    """
    Fetch JavaScript-rendered HTML using Playwright.

    Security measures:
    - Validate the initial URL.
    - Check robots.txt before navigation.
    - Restrict browser requests to the original website origin.
    - Validate every intercepted HTTP/HTTPS request.
    - Check robots.txt for intercepted requests.
    - Block non-GET requests and unsafe destinations.
    - Limit the returned HTML size to 5 MB.

    Note:
    Browser DNS resolution is not socket-pinned by this implementation.
    For production-grade SSRF protection, use a network-enforcing proxy
    that pins connections to verified public IP addresses.
    """

    if not isinstance(url, str) or not url.strip():
        raise ValueError("URL cannot be empty.")

    url = url.strip()

    # 1. Validate the initial URL.
    validate_url(url)

    # 2. Check whether the website allows crawling.
    if not check_robots_allowed(url):
        raise PermissionError(
            "Crawling is not allowed by robots.txt or its rules "
            "could not be checked."
        )

    original_origin = get_origin(url)

    async with async_playwright() as playwright:

        browser = await playwright.chromium.launch(
            headless=True,
        )

        try:
            context = await browser.new_context(
                java_script_enabled=True,
                accept_downloads=False,
                service_workers="block",
            )

            page = await context.new_page()

            page.set_default_navigation_timeout(timeout_ms)
            page.set_default_timeout(timeout_ms)

            # 3. Inspect every browser network request.
            async def protect_request(route):
                request = route.request
                request_url = request.url

                try:
                    # Only allow ordinary GET requests.
                    if request.method.upper() != "GET":
                        await route.abort()
                        return

                    # Only HTTP and HTTPS requests are permitted.
                    parsed = urlsplit(request_url)

                    if parsed.scheme.lower() not in ("http", "https"):
                        await route.abort()
                        return

                    # Block requests to a different origin.
                    if get_origin(request_url) != original_origin:
                        await route.abort()
                        return

                    # Validate the destination URL.
                    validate_url(request_url)

                    # Respect robots.txt for the requested resource.
                    if not check_robots_allowed(request_url):
                        await route.abort()
                        return

                    await route.continue_()

                except Exception:
                    # Fail closed: block requests that cannot be verified.
                    await route.abort()

            await context.route("**/*", protect_request)

            # 4. Open the page and allow JavaScript to execute.
            response = await page.goto(
                url,
                wait_until="domcontentloaded",
                timeout=timeout_ms,
            )

            if response is None:
                raise ValueError(
                    "The browser did not receive a page response."
                )

            if response.status >= 400:
                raise ValueError(
                    f"Website returned HTTP status {response.status}."
                )

            # 5. Extract the rendered HTML.
            html = await page.content()

            # 6. Enforce the HTML size limit.
            if len(html.encode("utf-8")) > MAX_HTML_SIZE:
                raise ValueError(
                    "Rendered HTML exceeds the 5 MB limit."
                )

            return html

        finally:
            await browser.close()
