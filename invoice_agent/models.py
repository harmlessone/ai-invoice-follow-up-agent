from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, date, datetime
from decimal import Decimal
from enum import StrEnum


def utc_now() -> datetime:
    return datetime.now(UTC)


class InvoiceStatus(StrEnum):
    OPEN = "open"
    OVERDUE = "overdue"
    PAID = "paid"
    DISPUTED = "disputed"
    ESCALATED = "escalated"


class ReplyIntent(StrEnum):
    PAID = "paid"
    DISPUTE = "dispute"
    PAYMENT_PLAN = "payment_plan"
    HUMAN = "human"
    UNKNOWN = "unknown"


@dataclass(frozen=True, slots=True)
class Invoice:
    invoice_id: str
    customer_id: str
    amount: Decimal
    currency: str
    due_date: date
    status: InvoiceStatus = InvoiceStatus.OPEN
    outstanding: Decimal | None = None
    reminder_count: int = 0
    created_at: datetime = field(default_factory=utc_now)

    def __post_init__(self) -> None:
        if not self.invoice_id.strip() or not self.customer_id.strip():
            raise ValueError("invoice_id and customer_id are required")
        if self.amount <= 0:
            raise ValueError("amount must be positive")
        if len(self.currency) != 3 or not self.currency.isalpha():
            raise ValueError("currency must be a three-letter code")
        if self.created_at.tzinfo is None:
            raise ValueError("created_at must be timezone-aware")
        outstanding = self.amount if self.outstanding is None else self.outstanding
        if outstanding < 0 or outstanding > self.amount:
            raise ValueError("outstanding must be between zero and amount")
        object.__setattr__(self, "currency", self.currency.upper())
        object.__setattr__(self, "outstanding", outstanding)


@dataclass(frozen=True, slots=True)
class Payment:
    payment_id: str
    invoice_id: str
    amount: Decimal
    received_at: datetime = field(default_factory=utc_now)

    def __post_init__(self) -> None:
        if not self.payment_id.strip() or not self.invoice_id.strip():
            raise ValueError("payment_id and invoice_id are required")
        if self.amount <= 0:
            raise ValueError("payment amount must be positive")
        if self.received_at.tzinfo is None:
            raise ValueError("received_at must be timezone-aware")


@dataclass(frozen=True, slots=True)
class OutboundReminder:
    invoice_id: str
    customer_id: str
    subject: str
    body: str
    correlation_id: str


@dataclass(frozen=True, slots=True)
class ProcessingSummary:
    evaluated: int
    reminders: int
    escalations: int
