import pytest
from fastapi.testclient import TestClient


@pytest.fixture
def tight_limiter_client():
    from rate_limit import limiter
    original = list(limiter._default_limits)
    limiter._default_limits = ["3/minute"]
    try:
        from main import app
        with TestClient(app) as c:
            yield c
    finally:
        limiter._default_limits = original


def test_rate_limit_returns_429(tight_limiter_client, auth_headers):
    url = "/api/phone/contacts"
    for _ in range(3):
        r = tight_limiter_client.get(url, headers=auth_headers)
        assert r.status_code == 200

    r = tight_limiter_client.get(url, headers=auth_headers)
    assert r.status_code == 429
    assert "Retry-After" in r.headers
    assert r.json()["detail"] == "Rate limit exceeded"
