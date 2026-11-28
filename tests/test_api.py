import hashlib
import hmac
import json
from datetime import UTC, datetime

from fastapi.testclient import TestClient

from invoice_agent.api import create_app
from invoice_agent.config import Settings


def client(tmp_path, **overrides):
    values = {
        "environment": "test",
        "database_path": str(tmp_path / "api.db"),
        "api_key": "a" * 32,
        "webhook_secret": "secret" * 6,
        "identity_key": "identity" * 5,
    } | overrides
    return TestClient(create_app(Settings(**values)))


def create_invoice(api, headers=None):
    return api.post(
        "/invoices",
        headers=headers if headers is not None else {"X-API-Key": "a" * 32},
        json={
            "invoice_id": "INV-1",
            "customer_id": "C-1",
            "amount": "100.00",
            "currency": "USD",
            "due_date": "2026-01-01",
        },
    )


def test_health_and_security_headers(tmp_path):
    response = client(tmp_path).get("/health/live")
    assert response.status_code == 200
    assert response.headers["x-content-type-options"] == "nosniff"
    assert response.headers["x-frame-options"] == "DENY"
    assert response.headers["x-request-id"]


def test_authentication(tmp_path):
    assert create_invoice(client(tmp_path), {}).status_code == 401


def test_create_get_and_duplicate(tmp_path):
    api = client(tmp_path)
    headers = {"X-API-Key": "a" * 32}
    created = create_invoice(api, headers)
    assert created.status_code == 201
    assert created.json()["currency"] == "USD"
    fetched = api.get("/invoices/INV-1", headers=headers)
    assert fetched.json()["event_count"] == 1
    assert create_invoice(api, headers).status_code == 409
    assert api.get("/invoices/missing", headers=headers).status_code == 404


def test_reply_and_follow_up(tmp_path):
    api = client(tmp_path)
    headers = {"X-API-Key": "a" * 32}
    create_invoice(api, headers)
    run = api.post("/follow-up/run", params={"today": "2026-01-02"}, headers=headers)
    assert run.json()["reminders"] == 1
    reply = api.post(
        "/invoices/INV-1/replies",
        headers=headers,
        json={"reply_id": "R-1", "text": "I need a payment plan"},
    )
    assert reply.json()["intent"] == "payment_plan"
    assert (
        api.post(
            "/invoices/missing/replies",
            headers=headers,
            json={"reply_id": "R-2", "text": "paid"},
        ).status_code
        == 404
    )


def test_signed_payment_webhook(tmp_path):
    api = client(tmp_path)
    headers = {"X-API-Key": "a" * 32}
    create_invoice(api, headers)
    payload = {
        "payment_id": "P-1",
        "invoice_id": "INV-1",
        "amount": "100.00",
        "received_at": datetime(2026, 1, 2, tzinfo=UTC).isoformat(),
    }
    body = json.dumps(payload, separators=(",", ":")).encode()
    digest = hmac.new(("secret" * 6).encode(), body, hashlib.sha256).hexdigest()
    response = api.post(
        "/webhooks/payments",
        content=body,
        headers={"Content-Type": "application/json", "X-Signature": f"sha256={digest}"},
    )
    assert response.status_code == 202
    assert response.json()["status"] == "paid"
    duplicate = api.post(
        "/webhooks/payments",
        content=body,
        headers={"Content-Type": "application/json", "X-Signature": f"sha256={digest}"},
    )
    assert duplicate.json()["duplicate"]


def test_webhook_rejects_bad_signature_and_payload(tmp_path):
    api = client(tmp_path)
    assert (
        api.post("/webhooks/payments", content=b"{}", headers={"X-Signature": "sha256=bad"}).status_code
        == 401
    )
    body = b"not-json"
    digest = hmac.new(("secret" * 6).encode(), body, hashlib.sha256).hexdigest()
    assert (
        api.post("/webhooks/payments", content=body, headers={"X-Signature": f"sha256={digest}"}).status_code
        == 400
    )


def test_invalid_amount(tmp_path):
    api = client(tmp_path)
    response = api.post(
        "/invoices",
        headers={"X-API-Key": "a" * 32},
        json={
            "invoice_id": "INV-1",
            "customer_id": "C-1",
            "amount": "NaN",
            "currency": "USD",
            "due_date": "2026-01-01",
        },
    )
    assert response.status_code == 422


def test_request_size_and_rate_limit(tmp_path):
    api = client(tmp_path, max_request_bytes=1024)
    assert (
        api.post(
            "/invoices",
            content=b"x" * 1025,
            headers={"Content-Length": "1025", "X-API-Key": "a" * 32},
        ).status_code
        == 413
    )
    limited = client(tmp_path / "rate", rate_limit_per_minute=1)
    assert limited.get("/health/live").status_code == 200
    assert limited.get("/health/live").status_code == 429
