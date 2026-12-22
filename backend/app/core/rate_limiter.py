
from slowapi import Limiter
from slowapi.util import get_remote_address

# Identify clients using their IP addresses.
limiter = Limiter(
    key_func=get_remote_address,
    default_limits=["10/minute"],
)
