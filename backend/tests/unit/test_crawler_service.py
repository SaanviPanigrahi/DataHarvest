
import pytest

from app.crawler import crawler_service


def test_crawl_page(monkeypatch):
    calls = []

    monkeypatch.setattr(
        crawler_service,
        "validate_url",
        lambda url: calls.append("validate"),
    )

    monkeypatch.setattr(
        crawler_service,
        "check_robots_allowed",
        lambda url: calls.append("robots") or True,
    )

    monkeypatch.setattr(
        crawler_service,
        "fetch_html",
        lambda url: calls.append("fetch") or """
            <html>
                <head><title>Test Website</title></head>
                <body>
                    <h1>Welcome</h1>
                    <a href="/about">About</a>
                    <p>Sample page content</p>
                </body>
            </html>
        """,
    )

    result = crawler_service.crawl_page("https://example.com")

    assert result["title"] == "Test Website"
    assert "Welcome" in result["headings"]
    assert result["links"][0]["url"] == "https://example.com/about"
    assert "Sample page content" in result["text"]

    # Confirm the checks happen before fetching.
    assert calls == ["validate", "robots", "fetch"]


def test_crawl_page_blocks_disallowed_website(monkeypatch):
    monkeypatch.setattr(
        crawler_service,
        "validate_url",
        lambda url: True,
    )

    monkeypatch.setattr(
        crawler_service,
        "check_robots_allowed",
        lambda url: False,
    )

    def fake_fetch(url):
        pytest.fail("Page should not be fetched when robots.txt blocks it.")

    monkeypatch.setattr(crawler_service, "fetch_html", fake_fetch)

    with pytest.raises(PermissionError):
        crawler_service.crawl_page("https://example.com/private")


def test_crawl_page_stops_when_url_validation_fails(monkeypatch):
    def reject_url(url):
        raise ValueError("Invalid URL")

    monkeypatch.setattr(crawler_service, "validate_url", reject_url)

    def fake_robots_check(url):
        pytest.fail("Robots checker should not run for an invalid URL.")

    monkeypatch.setattr(
        crawler_service,
        "check_robots_allowed",
        fake_robots_check,
    )

    with pytest.raises(ValueError):
        crawler_service.crawl_page("invalid-url")

def test_crawl_page_with_custom_extraction_rules(monkeypatch):
    monkeypatch.setattr(
        crawler_service,
        "validate_url",
        lambda url: None,
    )

    monkeypatch.setattr(
        crawler_service,
        "check_robots_allowed",
        lambda url: True,
    )

    monkeypatch.setattr(
        crawler_service,
        "fetch_html",
        lambda url: """
            <html>
                <body>
                    <h1>Example Product</h1>
                    <p class="price">999</p>
                </body>
            </html>
        """,
    )

    rules = {
        "product_name": "h1",
        "price": ".price",
    }

    result = crawler_service.crawl_page(
        "https://example.com",
        rules,
    )

    assert result["custom_fields"]["product_name"] == ["Example Product"]
    assert result["custom_fields"]["price"] == ["999"]
