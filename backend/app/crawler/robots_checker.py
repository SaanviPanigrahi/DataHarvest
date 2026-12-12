
from urllib.parse import urlsplit
from urllib.robotparser import RobotFileParser

from app.crawler.safe_request import safe_get


USER_AGENT = "DataHarvest"


def check_robots_allowed(
    page_url: str,
    user_agent: str = USER_AGENT,
) -> bool:
    """
    Check whether robots.txt allows crawling.

    If the rules cannot be retrieved or parsed safely,
    crawling is blocked.
    """

    try:
        parsed_url = urlsplit(page_url)

        scheme = parsed_url.scheme.lower()

        if scheme not in ("http", "https"):
            return False

        if not parsed_url.hostname:
            return False

        if parsed_url.username or parsed_url.password:
            return False

        # Allow only standard web ports.
        expected_port = 443 if scheme == "https" else 80
        requested_port = parsed_url.port

        if requested_port is not None and requested_port != expected_port:
            return False

        # Build robots.txt URL without page path, query or fragment.
        hostname = parsed_url.hostname
        if ":" in hostname and not hostname.startswith("["):
            hostname = f"[{hostname}]"

        robots_url = f"{scheme}://{hostname}/robots.txt"

        response = safe_get(robots_url)

        # A missing robots.txt file means no published restrictions.
        if response.status_code in (404, 410):
            return True

        # Fail closed for other unsuccessful responses.
        if response.status_code != 200:
            return False

        parser = RobotFileParser()
        parser.parse(response.text.splitlines())

        return parser.can_fetch(user_agent, page_url)

    except Exception:
        # Fail closed if URL parsing, network access,
        # or robots.txt processing encounters an unexpected error.
        return False
