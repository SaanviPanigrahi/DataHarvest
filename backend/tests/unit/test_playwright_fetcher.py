
import pytest

from unittest.mock import AsyncMock, MagicMock

from app.crawler import playwright_fetcher


def test_get_origin_https():
    result = playwright_fetcher.get_origin(
        "https://example.com/products"
    )

    assert result == ("https", "example.com", 443)


def test_get_origin_custom_path_and_port():
    result = playwright_fetcher.get_origin(
        "http://example.com:80/products"
    )

    assert result == ("http", "example.com", 80)


def create_fake_playwright(monkeypatch, status=200, html="<html></html>"):
    fake_page = MagicMock()
    fake_page.goto = AsyncMock(return_value=MagicMock(status=status))
    fake_page.content = AsyncMock(return_value=html)

    fake_context = MagicMock()
    fake_context.new_page = AsyncMock(return_value=fake_page)
    fake_context.route = AsyncMock()

    fake_browser = MagicMock()
    fake_browser.new_context = AsyncMock(return_value=fake_context)
    fake_browser.close = AsyncMock()

    fake_chromium = MagicMock()
    fake_chromium.launch = AsyncMock(return_value=fake_browser)

    fake_playwright = MagicMock()
    fake_playwright.chromium = fake_chromium

    class FakePlaywrightManager:
        async def __aenter__(self):
            return fake_playwright

        async def __aexit__(self, exc_type, exc, traceback):
            return False

    monkeypatch.setattr(
        playwright_fetcher,
        "async_playwright",
        lambda: FakePlaywrightManager(),
    )

    return fake_page, fake_browser


@pytest.mark.asyncio
async def test_fetch_rendered_html_successfully(monkeypatch):
    monkeypatch.setattr(
        playwright_fetcher,
        "validate_url",
        lambda url: True,
    )

    monkeypatch.setattr(
        playwright_fetcher,
        "check_robots_allowed",
        lambda url: True,
    )

    html = "<html><body>Dynamic Page</body></html>"

    fake_page, fake_browser = create_fake_playwright(
        monkeypatch,
        status=200,
        html=html,
    )

    result = await playwright_fetcher.fetch_rendered_html(
        "https://example.com"
    )

    assert result == html
    fake_browser.close.assert_awaited_once()


@pytest.mark.asyncio
async def test_fetch_blocks_invalid_url(monkeypatch):
    def reject_url(url):
        raise ValueError("Invalid URL")

    monkeypatch.setattr(
        playwright_fetcher,
        "validate_url",
        reject_url,
    )

    with pytest.raises(ValueError, match="Invalid URL"):
        await playwright_fetcher.fetch_rendered_html(
            "http://localhost"
        )


@pytest.mark.asyncio
async def test_fetch_blocks_robots_disallowed_website(monkeypatch):
    monkeypatch.setattr(
        playwright_fetcher,
        "validate_url",
        lambda url: True,
    )

    monkeypatch.setattr(
        playwright_fetcher,
        "check_robots_allowed",
        lambda url: False,
    )

    with pytest.raises(PermissionError, match="robots.txt"):
        await playwright_fetcher.fetch_rendered_html(
            "https://example.com/private"
        )


@pytest.mark.asyncio
async def test_fetch_rejects_failed_http_response(monkeypatch):
    monkeypatch.setattr(
        playwright_fetcher,
        "validate_url",
        lambda url: True,
    )

    monkeypatch.setattr(
        playwright_fetcher,
        "check_robots_allowed",
        lambda url: True,
    )

    fake_page, fake_browser = create_fake_playwright(
        monkeypatch,
        status=404,
    )

    with pytest.raises(ValueError, match="HTTP status 404"):
        await playwright_fetcher.fetch_rendered_html(
            "https://example.com"
        )

    fake_browser.close.assert_awaited_once()


@pytest.mark.asyncio
async def test_fetch_rejects_oversized_html(monkeypatch):
    monkeypatch.setattr(
        playwright_fetcher,
        "validate_url",
        lambda url: True,
    )

    monkeypatch.setattr(
        playwright_fetcher,
        "check_robots_allowed",
        lambda url: True,
    )

    oversized_html = "x" * (
        playwright_fetcher.MAX_HTML_SIZE + 1
    )

    fake_page, fake_browser = create_fake_playwright(
        monkeypatch,
        status=200,
        html=oversized_html,
    )

    with pytest.raises(ValueError, match="exceeds the 5 MB limit"):
        await playwright_fetcher.fetch_rendered_html(
            "https://example.com"
        )

    fake_browser.close.assert_awaited_once()
