
import pytest
from unittest.mock import MagicMock

from app.crawler import safe_request
from app.crawler.safe_request import (
    PinnedHTTPConnection,
    PinnedHTTPSConnection,
)


# 1. Public IP resolution
def test_resolves_public_ip(monkeypatch):
    monkeypatch.setattr(
        safe_request.socket,
        "getaddrinfo",
        lambda *args, **kwargs: [
            (2, 1, 6, "", ("93.184.216.34", 443))
        ],
    )

    hostname, port, family, sockaddr = (
        safe_request.resolve_public_address("https://example.com")
    )

    assert hostname == "example.com"
    assert port == 443
    assert sockaddr[0] == "93.184.216.34"


# 2. Private IP rejection
def test_rejects_private_ip(monkeypatch):
    monkeypatch.setattr(
        safe_request.socket,
        "getaddrinfo",
        lambda *args, **kwargs: [
            (2, 1, 6, "", ("192.168.1.10", 443))
        ],
    )

    with pytest.raises(ValueError, match="non-public"):
        safe_request.resolve_public_address("https://example.com")


# 3. Mixed public and private IP rejection
def test_rejects_mixed_public_and_private_ips(monkeypatch):
    monkeypatch.setattr(
        safe_request.socket,
        "getaddrinfo",
        lambda *args, **kwargs: [
            (2, 1, 6, "", ("93.184.216.34", 443)),
            (2, 1, 6, "", ("10.0.0.5", 443)),
        ],
    )

    with pytest.raises(ValueError, match="non-public"):
        safe_request.resolve_public_address("https://example.com")


# 4. Unsupported scheme rejection
def test_rejects_unsupported_scheme():
    with pytest.raises(ValueError, match="HTTP and HTTPS"):
        safe_request.resolve_public_address("ftp://example.com")


# 5. URL credentials rejection
def test_rejects_url_credentials():
    with pytest.raises(ValueError, match="credentials"):
        safe_request.resolve_public_address(
            "https://user:password@example.com"
        )


# 6. Localhost rejection
def test_rejects_localhost():
    with pytest.raises(ValueError, match="Localhost"):
        safe_request.resolve_public_address("http://localhost")


# 7. HTTP connection uses verified IP
def test_http_connection_uses_verified_ip(monkeypatch):
    fake_socket = MagicMock()

    monkeypatch.setattr(
        "app.crawler.safe_request.socket.socket",
        lambda family, socktype: fake_socket,
    )

    connection = PinnedHTTPConnection(
        hostname="example.com",
        port=80,
        family=2,
        sockaddr=("93.184.216.34", 80),
        timeout=10,
    )

    connection.connect()

    fake_socket.connect.assert_called_once_with(
        ("93.184.216.34", 80)
    )

    assert connection.sock is fake_socket
    connection.close()


# 8. HTTPS preserves hostname verification
def test_https_connection_preserves_hostname_verification(monkeypatch):
    fake_socket = MagicMock()
    fake_wrapped_socket = MagicMock()
    fake_context = MagicMock()

    fake_context.wrap_socket.return_value = fake_wrapped_socket

    monkeypatch.setattr(
        "app.crawler.safe_request.socket.socket",
        lambda family, socktype: fake_socket,
    )

    connection = PinnedHTTPSConnection(
        hostname="example.com",
        port=443,
        family=2,
        sockaddr=("93.184.216.34", 443),
        timeout=10,
    )

    connection._context = fake_context
    connection.connect()

    fake_socket.connect.assert_called_once_with(
        ("93.184.216.34", 443)
    )

    fake_context.wrap_socket.assert_called_once_with(
        fake_socket,
        server_hostname="example.com",
    )

    assert connection.sock is fake_wrapped_socket
    connection.close()


# 9. Safe GET handles connection failure
def test_safe_get_handles_connection_failure(monkeypatch):
    fake_connection = MagicMock()
    fake_connection.request.side_effect = OSError("Connection failed")

    monkeypatch.setattr(
        safe_request,
        "resolve_public_address",
        lambda url: (
            "example.com",
            80,
            2,
            ("93.184.216.34", 80),
        ),
    )

    monkeypatch.setattr(
        safe_request,
        "PinnedHTTPConnection",
        lambda *args, **kwargs: fake_connection,
    )

    with pytest.raises(OSError, match="Connection failed"):
        safe_request.safe_get("http://example.com")

    fake_connection.close.assert_called_once()


# 10. Safe GET rejects oversized response
def test_safe_get_rejects_oversized_response(monkeypatch):
    fake_connection = MagicMock()

    fake_response = MagicMock()
    fake_response.status = 200
    fake_response.read.return_value = (
        b"x" * (safe_request.MAX_RESPONSE_SIZE + 1)
    )

    fake_connection.getresponse.return_value = fake_response

    monkeypatch.setattr(
        safe_request,
        "resolve_public_address",
        lambda url: (
            "example.com",
            80,
            2,
            ("93.184.216.34", 80),
        ),
    )

    monkeypatch.setattr(
        safe_request,
        "PinnedHTTPConnection",
        lambda *args, **kwargs: fake_connection,
    )

    with pytest.raises(ValueError, match="exceeds the 5 MB limit"):
        safe_request.safe_get("http://example.com")

    fake_connection.close.assert_called_once()


# 11. Standard HTTP port is allowed
def test_allows_standard_http_port(monkeypatch):
    monkeypatch.setattr(
        safe_request.socket,
        "getaddrinfo",
        lambda *args, **kwargs: [
            (2, 1, 6, "", ("93.184.216.34", 80))
        ],
    )

    result = safe_request.resolve_public_address(
        "http://example.com:80"
    )

    assert result[1] == 80


# 12. Standard HTTPS port is allowed
def test_allows_standard_https_port(monkeypatch):
    monkeypatch.setattr(
        safe_request.socket,
        "getaddrinfo",
        lambda *args, **kwargs: [
            (2, 1, 6, "", ("93.184.216.34", 443))
        ],
    )

    result = safe_request.resolve_public_address(
        "https://example.com:443"
    )

    assert result[1] == 443


# 13. Non-standard HTTP port is rejected
def test_rejects_nonstandard_http_port():
    with pytest.raises(ValueError, match="standard web ports"):
        safe_request.resolve_public_address(
            "http://example.com:8080"
        )


# 14. Non-standard HTTPS port is rejected
def test_rejects_nonstandard_https_port():
    with pytest.raises(ValueError, match="standard web ports"):
        safe_request.resolve_public_address(
            "https://example.com:8443"
        )
