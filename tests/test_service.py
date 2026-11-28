from dataclasses import replace
from datetime import date
from decimal import Decimal

import pytest

from invoice_agent.models import InvoiceStatus, Payment, ReplyIntent
from invoice_agent.outbox import ReliableOutbox, ReminderSender


def test_create_invoice(service, store, invoice):
    service.create_invoice(invoice)
    assert store.get_invoice(invoice.invoice_id) == invoice
    assert store.event_count(invoice.invoice_id) == 1


def test_full_and_partial_payment(service, invoice):
    service.create_invoice(invoice)
    partial, duplicate = service.record_payment(Payment("P-1", invoice.invoice_id, Decimal("40")))
    assert not duplicate
    assert partial.outstanding == Decimal("60")
    paid, _ = service.record_payment(Payment("P-2", invoice.invoice_id, Decimal("60")))
    assert paid.status == InvoiceStatus.PAID


def test_duplicate_payment(service, invoice):
    service.create_invoice(invoice)
    payment = Payment("P-1", invoice.invoice_id, Decimal("10"))
    service.record_payment(payment)
    unchanged, duplicate = service.record_payment(payment)
    assert duplicate
    assert unchanged.outstanding == Decimal("90")


def test_overpayment_and_unknown_invoice(service, invoice):
    service.create_invoice(invoice)
    with pytest.raises(ValueError, match="exceeds"):
        service.record_payment(Payment("P-1", invoice.invoice_id, Decimal("101")))
    with pytest.raises(KeyError):
        service.record_payment(Payment("P-2", "missing", Decimal("1")))


def test_disputed_payment_requires_human(service, store, invoice):
    service.create_invoice(invoice)
    store.save_invoice(replace(invoice, status=InvoiceStatus.DISPUTED))
    with pytest.raises(ValueError, match="human"):
        service.record_payment(Payment("P-1", invoice.invoice_id, Decimal("1")))


@pytest.mark.parametrize(
    "text,intent,status",
    [
        ("This is wrong", ReplyIntent.DISPUTE, InvoiceStatus.DISPUTED),
        ("I already paid", ReplyIntent.PAID, InvoiceStatus.ESCALATED),
        ("I need a payment plan", ReplyIntent.PAYMENT_PLAN, InvoiceStatus.ESCALATED),
        ("human please", ReplyIntent.HUMAN, InvoiceStatus.ESCALATED),
        ("thank you", ReplyIntent.UNKNOWN, InvoiceStatus.OPEN),
    ],
)
def test_reply_flow(service, store, invoice, text, intent, status):
    service.create_invoice(invoice)
    result, duplicate = service.process_reply(invoice.invoice_id, "R-1", text)
    assert result == intent and not duplicate
    assert store.get_invoice(invoice.invoice_id).status == status


def test_duplicate_reply(service, invoice):
    service.create_invoice(invoice)
    service.process_reply(invoice.invoice_id, "R-1", "paid")
    _, duplicate = service.process_reply(invoice.invoice_id, "R-1", "paid")
    assert duplicate


def test_follow_up_sends_and_respects_interval(service, store, sender, invoice):
    service.create_invoice(invoice)
    first = service.run_follow_up(date(2026, 1, 2))
    assert first.reminders == 1
    assert len(sender.sent) == 1
    second = service.run_follow_up(date(2026, 1, 3))
    assert second.reminders == 0
    assert store.get_invoice(invoice.invoice_id).reminder_count == 1


def test_follow_up_escalates_after_maximum(service, store, invoice):
    service.create_invoice(invoice)
    store.save_invoice(replace(invoice, status=InvoiceStatus.OVERDUE, reminder_count=2))
    summary = service.run_follow_up(date(2026, 1, 10))
    assert summary.escalations == 1
    assert store.get_invoice(invoice.invoice_id).status == InvoiceStatus.ESCALATED


class AlwaysFail(ReminderSender):
    def send(self, reminder):
        raise RuntimeError("down")


def test_failed_reminder_is_audited(service, store, invoice):
    service.create_invoice(invoice)
    service.outbox = ReliableOutbox(AlwaysFail(), max_attempts=1)
    summary = service.run_follow_up(date(2026, 1, 2))
    assert summary.reminders == 0
    assert store.event_count(invoice.invoice_id) == 2
