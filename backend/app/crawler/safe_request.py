
import http.client
import ipaddress
import socket
import ssl

from dataclasses import dataclass
from urllib.parse import urlsplit


MAX_RESPONSE_SIZE = 5 * 1024 * 1024  # 5 MB


@dataclass
class SafeResponse:
    status_code: int
    text: str
    headers: object


def resolve_public_address(url: str):
    """Resolve a URL once and return a verified public IP address."""

    parsed = urlsplit(url)

    if parsed.scheme not in ("http", "https"):
        raise ValueError("Only HTTP and HTTPS URLs are allowed.")

    if not parsed.hostname:
        raise ValueError("URL must contain a hostname.")

    if parsed.username or parsed.password:
        raise ValueError("URL credentials are not allowed.")

    hostname = parsed.hostname.rstrip(".").lower()

    if hostname == "localhost" or hostname.endswith(".localhost"):
        raise ValueError("Localhost URLs are not allowed.")

    # Allow only standard web ports.
    expected_port = 443 if parsed.scheme == "https" else 80
    requested_port = parsed.port

    if requested_port is not None and requested_port != expected_port:
        raise ValueError(
            "Only standard web ports are allowed: HTTP 80 and HTTPS 443."
        )

    port = expected_port

    try:
        addresses = socket.getaddrinfo(
            hostname,
            port,
            type=socket.SOCK_STREAM,
        )
    except (socket.gaierror, OSError):
        raise ValueError("Unable to resolve website hostname.")

    if not addresses:
        raise ValueError("Hostname could not be resolved.")

    # Reject the hostname if even one returned address is non-public.
    for address in addresses:
        ip = ipaddress.ip_address(address[4][0])

        if not ip.is_global:
            raise ValueError("Private or non-public IP addresses are blocked.")

    # Return one of the exact addresses already checked.
    family, socktype, protocol, _, sockaddr = addresses[0]

    return hostname, port, family, sockaddr


class PinnedHTTPConnection(http.client.HTTPConnection):
    """HTTP connection that connects to an already-resolved IP."""

    def __init__(self, hostname, port, family, sockaddr, timeout):
        super().__init__(hostname, port, timeout=timeout)
        self.family = family
        self.sockaddr = sockaddr

    def connect(self):
        sock = socket.socket(self.family, socket.SOCK_STREAM)
        sock.settimeout(self.timeout)
        sock.connect(self.sockaddr)
        self.sock = sock


class PinnedHTTPSConnection(http.client.HTTPSConnection):
    """HTTPS connection pinned to an already-checked IP."""

    def __init__(self, hostname, port, family, sockaddr, timeout):
        super().__init__(
            hostname,
            port,
            timeout=timeout,
            context=ssl.create_default_context(),
        )
        self.family = family
        self.sockaddr = sockaddr

    def connect(self):
        sock = socket.socket(self.family, socket.SOCK_STREAM)
        sock.settimeout(self.timeout)
        sock.connect(self.sockaddr)

        # Keep the original hostname for TLS certificate verification.
        self.sock = self._context.wrap_socket(
            sock,
            server_hostname=self.host,
        )


def safe_get(url: str, timeout: float = 15.0) -> SafeResponse:
    """Fetch a URL using a verified, pinned public IP address."""

    hostname, port, family, sockaddr = resolve_public_address(url)
    parsed = urlsplit(url)

    path = parsed.path or "/"

    if parsed.query:
        path += "?" + parsed.query

    if parsed.scheme == "https":
        connection = PinnedHTTPSConnection(
            hostname, port, family, sockaddr, timeout
        )
    else:
        connection = PinnedHTTPConnection(
            hostname, port, family, sockaddr, timeout
        )

    try:
        connection.request(
            "GET",
            path,
            headers={
                "Host": parsed.netloc,
                "User-Agent": "DataHarvest/0.1 (educational research crawler)",
                "Accept": "text/html,application/xhtml+xml,*/*;q=0.8",
            },
        )

        response = connection.getresponse()

        body = response.read(MAX_RESPONSE_SIZE + 1)

        if len(body) > MAX_RESPONSE_SIZE:
            raise ValueError("Website response exceeds the 5 MB limit.")

        encoding = response.headers.get_content_charset() or "utf-8"

        return SafeResponse(
            status_code=response.status,
            text=body.decode(encoding, errors="replace"),
            headers=response.headers,
        )

    finally:
        connection.close()
