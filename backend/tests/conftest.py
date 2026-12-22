import pytest
from app.core.rate_limiter import limiter


@pytest.fixture(autouse=True)
def disable_rate_limits_during_tests(monkeypatch):
    monkeypatch.setattr(limiter, "enabled", False)