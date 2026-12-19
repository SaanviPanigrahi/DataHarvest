
"""
Retry configuration for DataHarvest background crawling tasks.

Only known temporary network failures should be retried.
"""

from playwright.async_api import TimeoutError as PlaywrightTimeoutError


# Maximum retries after the first attempt.
MAX_RETRIES = 3

# Delay between retries, in seconds.
RETRY_DELAY_SECONDS = 60


# Known temporary failures.
RETRYABLE_EXCEPTIONS = (
    TimeoutError,
    ConnectionError,
    PlaywrightTimeoutError,
)


def should_retry(error: Exception) -> bool:
    """
    Return True only for known temporary network failures.
    """

    if isinstance(error, (ValueError, PermissionError)):
        return False

    return isinstance(error, RETRYABLE_EXCEPTIONS)
