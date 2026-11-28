from __future__ import annotations

import hmac
import json
import secrets
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any

from fastapi import FastAPI, Header, HTTPException, Request, Response
from pydantic import BaseModel, Field

from .classifier import ReplyClassifier
from .composer import ReminderComposer
from .config import Settings, load_settings
from .models import Invoice, Payment
from .outbox import RecordingSender, ReliableOutbox
from .policy import ReminderPolicy
from .security import RateLimiter, hash_identifier, verify_signature
from .service import InvoiceService
from .store import InvoiceStore


class InvoiceInput(BaseModel):
    invoice_id: str = Field(min_length=1, max_length=128)
    customer_id: str = Field(min_length=1, max_length=128)
    amount: str
    currency: str = Field(min_length=3, max_length=3)
    due_date: date


class PaymentInput(BaseModel):
    payment_id: str = Field(min_length=1, max_length=128)
    invoice_id: str = Field(min_length=1, max_length=128)
    amount: str


class ReplyInput(BaseModel):
    reply_id: str = Field(min_length=1, max_length=128)
    text: str = Field(min_length=1, max_length=4_096)


def build_service(settings: Settings) -> InvoiceService:
    return InvoiceService(
        store=InvoiceStore(settings.database_path),
        policy=ReminderPolicy(settings.max_reminders, settings.reminder_interval_days),
        composer=ReminderComposer(settings.company_name),
        classifier=ReplyClassifier(),
        outbox=ReliableOutbox(RecordingSender()),
    )


def create_app(settings: Settings | None = None) -> FastAPI:
    config = settings or load_settings()
    service = build_service(config)
    limiter = RateLimiter(config.rate_limit_per_minute)
    app = FastAPI(
        title="AI Invoice Follow-up Agent",
        version="1.0.0",
        docs_url=None if config.is_production else "/docs",
        redoc_url=None,
    )
    app.state.service = service
    app.state.settings = config

    @app.middleware("http")
    async def security_middleware(request: Request, call_next):
        request_id = request.headers.get("X-Request-ID") or secrets.token_hex(12)
        length = request.headers.get("content-length")
        if length:
            try:
                if int(length) > config.max_request_bytes:
                    return Response("request too large", status_code=413)
            except ValueError:
                return Response("invalid content length", status_code=400)
        identity = hash_identifier(request.client.host if request.client else "unknown", "rate-limit-key")
        if not limiter.allow(identity):
            return Response("rate limit exceeded", status_code=429)
        response = await call_next(request)
        response.headers.update(
            {
                "X-Request-ID": request_id,
                "X-Content-Type-Options": "nosniff",
                "X-Frame-Options": "DENY",
                "Referrer-Policy": "no-referrer",
                "Cache-Control": "no-store",
            }
        )
        return response

    def authorize(provided: str | None) -> None:
        if config.api_key and (provided is None or not hmac.compare_digest(provided, config.api_key)):
            raise HTTPException(status_code=401, detail="invalid API key")

    def decimal_value(value: str) -> Decimal:
        try:
            result = Decimal(value)
        except InvalidOperation as exc:
            raise HTTPException(status_code=422, detail="invalid decimal amount") from exc
        if not result.is_finite():
            raise HTTPException(status_code=422, detail="amount must be finite")
        return result

    @app.get("/health/live")
    def live() -> dict[str, str]:
        return {"status": "alive"}

    @app.get("/health/ready")
    def ready() -> dict[str, str]:
        Path(config.database_path).parent.mkdir(parents=True, exist_ok=True)
        return {"status": "ready"}

    @app.post("/invoices", status_code=201)
    def create_invoice(payload: InvoiceInput, x_api_key: str | None = Header(default=None)) -> dict[str, Any]:
        authorize(x_api_key)
        try:
            invoice = service.create_invoice(
                Invoice(
                    payload.invoice_id,
                    payload.customer_id,
                    decimal_value(payload.amount),
                    payload.currency,
                    payload.due_date,
                )
            )
        except ValueError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc
        return invoice_view(invoice)

    @app.get("/invoices/{invoice_id}")
    def get_invoice(invoice_id: str, x_api_key: str | None = Header(default=None)) -> dict[str, Any]:
        authorize(x_api_key)
        invoice = service.store.get_invoice(invoice_id)
        if invoice is None:
            raise HTTPException(status_code=404, detail="invoice not found")
        return invoice_view(invoice) | {"event_count": service.store.event_count(invoice_id)}

    @app.post("/invoices/{invoice_id}/replies")
    def reply(
        invoice_id: str, payload: ReplyInput, x_api_key: str | None = Header(default=None)
    ) -> dict[str, Any]:
        authorize(x_api_key)
        try:
            intent, duplicate = service.process_reply(invoice_id, payload.reply_id, payload.text)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail="invoice not found") from exc
        return {"intent": intent.value, "duplicate": duplicate}

    @app.post("/follow-up/run")
    def run_follow_up(today: date, x_api_key: str | None = Header(default=None)) -> dict[str, int]:
        authorize(x_api_key)
        summary = service.run_follow_up(today)
        return {
            "evaluated": summary.evaluated,
            "reminders": summary.reminders,
            "escalations": summary.escalations,
        }

    @app.post("/webhooks/payments", status_code=202)
    async def payment_webhook(
        request: Request, x_signature: str | None = Header(default=None)
    ) -> dict[str, Any]:
        body = await request.body()
        if not verify_signature(body, x_signature, config.webhook_secret):
            raise HTTPException(status_code=401, detail="invalid webhook signature")
        try:
            payload = json.loads(body)
            payment = Payment(
                str(payload["payment_id"]),
                str(payload["invoice_id"]),
                decimal_value(str(payload["amount"])),
                datetime.fromisoformat(payload["received_at"]),
            )
            invoice, duplicate = service.record_payment(payment)
        except (KeyError, TypeError, ValueError) as exc:
            raise HTTPException(status_code=400, detail="invalid payment payload") from exc
        return {"invoice_id": invoice.invoice_id, "status": invoice.status.value, "duplicate": duplicate}

    return app


def invoice_view(invoice: Invoice) -> dict[str, Any]:
    return {
        "invoice_id": invoice.invoice_id,
        "customer_id": invoice.customer_id,
        "amount": str(invoice.amount),
        "currency": invoice.currency,
        "due_date": invoice.due_date.isoformat(),
        "status": invoice.status.value,
        "outstanding": str(invoice.outstanding),
        "reminder_count": invoice.reminder_count,
    }


app = create_app()
