
from copy import deepcopy
from urllib.parse import urlsplit, urlunsplit


def clean_text(value: str) -> str:
    """Remove unnecessary whitespace from text."""
    return " ".join(value.split())


def normalize_url(url: str) -> str:
    """
    Normalize an absolute HTTP or HTTPS URL.

    - Lowercase the scheme and hostname.
    - Remove URL fragments.
    - Remove default ports.
    - Preserve the path and query string.
    """

    try:
        parsed = urlsplit(url)

        if parsed.scheme.lower() not in ("http", "https"):
            return url

        if not parsed.hostname or parsed.username or parsed.password:
            return url

        scheme = parsed.scheme.lower()
        hostname = parsed.hostname.lower()
        port = parsed.port

        if ":" in hostname and not hostname.startswith("["):
            hostname = f"[{hostname}]"

        if port and not (
            (scheme == "http" and port == 80)
            or (scheme == "https" and port == 443)
        ):
            netloc = f"{hostname}:{port}"
        else:
            netloc = hostname

        return urlunsplit((
            scheme,
            netloc,
            parsed.path,
            parsed.query,
            "",
        ))

    except ValueError:
        return url


def remove_duplicate_links(links: list) -> list:
    """Remove duplicate links while preserving their original order."""

    unique_links = []
    seen_urls = set()

    for link in links:
        if not isinstance(link, dict):
            continue

        url = link.get("url")

        if not isinstance(url, str):
            continue

        normalized_url = normalize_url(url)

        if normalized_url in seen_urls:
            continue

        seen_urls.add(normalized_url)

        cleaned_link = deepcopy(link)
        cleaned_link["url"] = normalized_url
        cleaned_link["text"] = clean_text(
            str(cleaned_link.get("text", ""))
        )

        unique_links.append(cleaned_link)

    return unique_links


def enrich_extracted_data(data: dict) -> dict:
    """
    Clean and standardize extracted webpage information.

    Original input data remains unchanged.
    """

    enriched_data = deepcopy(data)

    if isinstance(enriched_data.get("url"), str):
        enriched_data["url"] = normalize_url(
            enriched_data["url"]
        )

    if isinstance(enriched_data.get("title"), str):
        enriched_data["title"] = clean_text(
            enriched_data["title"]
        )

    if isinstance(enriched_data.get("text"), str):
        enriched_data["text"] = clean_text(
            enriched_data["text"]
        )

    if isinstance(enriched_data.get("headings"), list):
        enriched_data["headings"] = [
            clean_text(heading)
            for heading in enriched_data["headings"]
            if isinstance(heading, str) and clean_text(heading)
        ]

    if isinstance(enriched_data.get("links"), list):
        enriched_data["links"] = remove_duplicate_links(
            enriched_data["links"]
        )

    if isinstance(enriched_data.get("custom_fields"), dict):
        cleaned_fields = {}

        for field_name, values in enriched_data["custom_fields"].items():
            if isinstance(values, list):
                cleaned_fields[field_name] = [
                    clean_text(value)
                    for value in values
                    if isinstance(value, str) and clean_text(value)
                ]
            else:
                cleaned_fields[field_name] = values

        enriched_data["custom_fields"] = cleaned_fields

    return enriched_data
