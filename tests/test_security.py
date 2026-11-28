import hashlib
import hmac

from invoice_agent.security import RateLimiter, hash_identifier, verify_signature


def test_signature_verification():
    body = b'{"ok":true}'
    digest = hmac.new(b"secret", body, hashlib.sha256).hexdigest()
    assert verify_signature(body, f"sha256={digest}", "secret")
    assert not verify_signature(body, "sha256=bad", "secret")
    assert not verify_signature(body, None, "secret")


def test_identifier_is_hashed():
    result = hash_identifier("customer@example.com", "key")
    assert result == hash_identifier("customer@example.com", "key")
    assert "customer" not in result


def test_rate_limiter_window():
    limiter = RateLimiter(2, 60)
    assert limiter.allow("client", 0)
    assert limiter.allow("client", 1)
    assert not limiter.allow("client", 2)
    assert limiter.allow("client", 60)
