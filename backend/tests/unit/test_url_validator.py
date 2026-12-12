
import pytest

from app.crawler import url_validator


def test_rejects_empty_url():
    with pytest.raises(ValueError):
        url_validator.validate_url("")


def test_rejects_invalid_scheme():
    with pytest.raises(ValueError, match="Only HTTP and HTTPS"):
        url_validator.validate_url("ftp://example.com")


def test_rejects_localhost():
    with pytest.raises(ValueError, match="Localhost"):
        url_validator.validate_url("http://localhost")


def test_rejects_localhost_subdomain():
    with pytest.raises(ValueError, match="Localhost"):
        url_validator.validate_url("http://test.localhost")


def test_rejects_private_ip():
    with pytest.raises(ValueError, match="non-public"):
        url_validator.validate_url("http://127.0.0.1")


def test_rejects_credentials():
    with pytest.raises(ValueError, match="credentials"):
        url_validator.validate_url("https://user:password@example.com")


def test_rejects_non_public_dns_address(monkeypatch):
    monkeypatch.setattr(
        url_validator.socket,
        "getaddrinfo",
        lambda *args, **kwargs: [
            (2, 1, 6, "", ("192.168.1.10", 443))
        ],
    )

    with pytest.raises(ValueError, match="non-public"):
        url_validator.validate_url("https://example.com")


def test_accepts_public_website(monkeypatch):
    monkeypatch.setattr(
        url_validator.socket,
        "getaddrinfo",
        lambda *args, **kwargs: [
            (2, 1, 6, "", ("93.184.216.34", 443))
        ],
    )

    assert url_validator.validate_url("https://example.com") is True


def test_rejects_invalid_port():
    with pytest.raises(ValueError):
        url_validator.validate_url("https://example.com:99999")


def test_rejects_link_local_ip():
    with pytest.raises(ValueError, match="non-public"):
        url_validator.validate_url("http://169.254.169.254")


def test_rejects_ipv6_loopback():
    with pytest.raises(ValueError, match="non-public"):
        url_validator.validate_url("http://[::1]")

# 12. Standard HTTP port is allowed
def test_allows_standard_http_port(monkeypatch):
    monkeypatch.setattr(
        url_validator.socket,
        "getaddrinfo",
        lambda *args, **kwargs: [
            (2, 1, 6, "", ("93.184.216.34", 80))
        ],
    )

    assert url_validator.validate_url(
        "http://example.com:80"
    ) is True


# 13. Standard HTTPS port is allowed
def test_allows_standard_https_port(monkeypatch):
    monkeypatch.setattr(
        url_validator.socket,
        "getaddrinfo",
        lambda *args, **kwargs: [
            (2, 1, 6, "", ("93.184.216.34", 443))
        ],
    )

    assert url_validator.validate_url(
        "https://example.com:443"
    ) is True


# 14. Non-standard HTTP port is rejected
def test_rejects_nonstandard_http_port():
    with pytest.raises(ValueError, match="standard web ports"):
        url_validator.validate_url(
            "http://example.com:8080"
        )


# 15. Non-standard HTTPS port is rejected
def test_rejects_nonstandard_https_port():
    with pytest.raises(ValueError, match="standard web ports"):
        url_validator.validate_url(
            "https://example.com:8443"
        )
