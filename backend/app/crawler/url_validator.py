
import ipaddress
import socket
from urllib.parse import urlsplit


def validate_url(url: str) -> bool:
    """
    Validate an HTTP or HTTPS URL and reject non-public destinations.
    Only standard web ports are allowed.
    """

    if not isinstance(url, str) or not url.strip():
        raise ValueError("URL cannot be empty.")

    try:
        parsed = urlsplit(url.strip())

        # Only HTTP and HTTPS are supported.
        scheme = parsed.scheme.lower()

        if scheme not in ("http", "https"):
            raise ValueError("Only HTTP and HTTPS URLs are allowed.")

        if not parsed.hostname:
            raise ValueError("URL must contain a hostname.")

        # Reject URLs containing usernames or passwords.
        if parsed.username or parsed.password:
            raise ValueError("URLs containing credentials are not allowed.")

        hostname = parsed.hostname.rstrip(".").lower()

        # Reject localhost names.
        if hostname == "localhost" or hostname.endswith(".localhost"):
            raise ValueError("Localhost URLs are not allowed.")

        # Allow only standard web ports.
        expected_port = 443 if scheme == "https" else 80
        requested_port = parsed.port

        if requested_port is not None and requested_port != expected_port:
            raise ValueError(
                "Only standard web ports are allowed: HTTP 80 and HTTPS 443."
            )

        port = expected_port

        # Resolve the hostname.
        addresses = socket.getaddrinfo(
            hostname,
            port,
            type=socket.SOCK_STREAM,
        )

        if not addresses:
            raise ValueError("Hostname could not be resolved.")

        # Every resolved IP address must be globally routable.
        for address in addresses:
            ip = ipaddress.ip_address(address[4][0])

            if not ip.is_global:
                raise ValueError(
                    "Private or non-public IP addresses are not allowed."
                )

        return True

    except ValueError:
        raise

    except (socket.gaierror, OSError):
        raise ValueError("Unable to resolve the website hostname.")
