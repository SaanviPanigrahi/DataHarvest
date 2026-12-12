
from app.crawler.safe_request import safe_get


def fetch_html(url: str) -> str:
    response = safe_get(url)

    # Reject redirects instead of following them.
    if 300 <= response.status_code < 400:
        raise ValueError(
            "Redirects are currently blocked for security reasons."
        )

    # Reject unsuccessful HTTP responses.
    if response.status_code >= 400:
        raise ValueError(
            f"Website returned HTTP status {response.status_code}."
        )

    return response.text
