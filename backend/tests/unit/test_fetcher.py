
from unittest.mock import MagicMock

import pytest

from app.crawler import fetcher


def test_fetch_html(monkeypatch):
    fake_response = MagicMock()
    fake_response.status_code = 200
    fake_response.text = "<html><title>Test</title></html>"

    monkeypatch.setattr(
        fetcher,
        "safe_get",
        lambda url: fake_response,
    )

    result = fetcher.fetch_html("https://example.com")

    assert result == "<html><title>Test</title></html>"


def test_fetch_html_rejects_redirects(monkeypatch):
    fake_response = MagicMock()
    fake_response.status_code = 302

    monkeypatch.setattr(
        fetcher,
        "safe_get",
        lambda url: fake_response,
    )

    with pytest.raises(ValueError, match="Redirects are currently blocked"):
        fetcher.fetch_html("https://example.com")


def test_fetch_html_rejects_server_errors(monkeypatch):
    fake_response = MagicMock()
    fake_response.status_code = 500

    monkeypatch.setattr(
        fetcher,
        "safe_get",
        lambda url: fake_response,
    )

    with pytest.raises(ValueError, match="HTTP status 500"):
        fetcher.fetch_html("https://example.com")
