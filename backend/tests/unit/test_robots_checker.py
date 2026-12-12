
from unittest.mock import MagicMock

from app.crawler import robots_checker


def mock_response(status_code, text=""):
    response = MagicMock()
    response.status_code = status_code
    response.text = text
    return response


def test_blocks_disallowed_page(monkeypatch):
    monkeypatch.setattr(
        robots_checker,
        "safe_get",
        lambda url: mock_response(
            200,
            "User-agent: *\nDisallow: /private/",
        ),
    )

    result = robots_checker.check_robots_allowed(
        "https://example.com/private/data"
    )

    assert result is False


def test_allows_public_page(monkeypatch):
    monkeypatch.setattr(
        robots_checker,
        "safe_get",
        lambda url: mock_response(
            200,
            "User-agent: *\nDisallow: /private/",
        ),
    )

    result = robots_checker.check_robots_allowed(
        "https://example.com/public/data"
    )

    assert result is True


def test_allows_when_robots_file_is_missing(monkeypatch):
    monkeypatch.setattr(
        robots_checker,
        "safe_get",
        lambda url: mock_response(404),
    )

    result = robots_checker.check_robots_allowed(
        "https://example.com/page"
    )

    assert result is True


def test_blocks_when_server_error_occurs(monkeypatch):
    monkeypatch.setattr(
        robots_checker,
        "safe_get",
        lambda url: mock_response(503),
    )

    result = robots_checker.check_robots_allowed(
        "https://example.com/page"
    )

    assert result is False


def test_blocks_when_safe_request_fails(monkeypatch):
    def failed_request(url):
        raise OSError("Connection failed")

    monkeypatch.setattr(
        robots_checker,
        "safe_get",
        failed_request,
    )

    result = robots_checker.check_robots_allowed(
        "https://example.com/page"
    )

    assert result is False

def test_blocks_unsupported_url_scheme():
    result = robots_checker.check_robots_allowed(
        "ftp://example.com/page"
    )

    assert result is False


def test_blocks_url_without_hostname():
    result = robots_checker.check_robots_allowed(
        "https:///page"
    )

    assert result is False


def test_allows_when_robots_file_returns_410(monkeypatch):
    monkeypatch.setattr(
        robots_checker,
        "safe_get",
        lambda url: mock_response(410),
    )

    result = robots_checker.check_robots_allowed(
        "https://example.com/page"
    )

    assert result is True


def test_blocks_when_robots_file_returns_403(monkeypatch):
    monkeypatch.setattr(
        robots_checker,
        "safe_get",
        lambda url: mock_response(403),
    )

    result = robots_checker.check_robots_allowed(
        "https://example.com/page"
    )

    assert result is False

def test_blocks_nonstandard_port():
    result = robots_checker.check_robots_allowed(
        "https://example.com:8443/page"
    )

    assert result is False


def test_blocks_url_with_credentials():
    result = robots_checker.check_robots_allowed(
        "https://user:password@example.com/page"
    )

    assert result is False


def test_blocks_when_robots_parser_raises(monkeypatch):
    def failed_parser():
        raise RuntimeError("Parsing failed")

    monkeypatch.setattr(
        robots_checker,
        "RobotFileParser",
        failed_parser,
    )

    monkeypatch.setattr(
        robots_checker,
        "safe_get",
        lambda url: mock_response(
            200,
            "User-agent: *\nAllow: /",
        ),
    )

    result = robots_checker.check_robots_allowed(
        "https://example.com/page"
    )

    assert result is False
