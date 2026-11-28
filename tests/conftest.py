from __future__ import annotations

from datetime import date
from decimal import Decimal

import pytest

from invoice_agent.classifier import ReplyClassifier
from invoice_agent.composer import ReminderComposer
from invoice_agent.models import Invoice
from invoice_agent.outbox import RecordingSender, ReliableOutbox
from invoice_agent.policy import ReminderPolicy
from invoice_agent.service import InvoiceService
from invoice_agent.store import InvoiceStore


@pytest.fixture
def store(tmp_path):
    return InvoiceStore(str(tmp_path / "test.db"))


@pytest.fixture
def sender():
    return RecordingSender()


@pytest.fixture
def service(store, sender):
    return InvoiceService(
        store,
        ReminderPolicy(max_reminders=2, interval_days=3),
        ReminderComposer("Demo Services"),
        ReplyClassifier(),
        ReliableOutbox(sender, max_attempts=2),
    )


@pytest.fixture
def invoice():
    return Invoice("INV-001", "customer-1", Decimal("100.00"), "usd", date(2026, 1, 1))
