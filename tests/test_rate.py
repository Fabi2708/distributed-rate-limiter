from app.rateLimiter import RateLimiter
from app.storage import Storage

def test_allow_requests():
    storage = Storage()
    rate_limiter = RateLimiter(storage)
    assert rate_limiter.allow_request("192.168.1.10") is True
    assert rate_limiter.allow_request("192.168.1.10") is True
    assert rate_limiter.allow_request("192.168.1.10") is False
    assert rate_limiter.allow_request("192.168.1.11") is True