from dataclasses import replace
from datetime import date
from decimal import Decimal

import pytest

from invoice_agent.models import InvoiceStatus, Payment


def test_invoice_round_trip(store, invoice):
    store.add_invoice(invoice)
    loaded = store.get_invoice(invoice.invoice_id)
    assert loaded == invoice


def test_duplicate_invoice_rejected(store, invoice):
    store.add_invoice(invoice)
    with pytest.raises(ValueError, match="already"):
        store.add_invoice(invoice)


def test_save_and_actionable(store, invoice):
    store.add_invoice(invoice)
    updated = replace(invoice, status=InvoiceStatus.OVERDUE, reminder_count=1)
    store.save_invoice(updated, date(2026, 1, 2))
    items = store.list_actionable()
    assert items[0][0].reminder_count == 1
    assert items[0][1] == date(2026, 1, 2)


def test_claims_are_idempotent(store, invoice):
    store.add_invoice(invoice)
    payment = Payment("P-1", invoice.invoice_id, Decimal("1"))
    assert store.claim_payment(payment)
    assert not store.claim_payment(payment)
    assert store.claim_reply("R-1")
    assert not store.claim_reply("R-1")


def test_events(store, invoice):
    store.add_invoice(invoice)
    store.append_event(invoice.invoice_id, "test", {"ok": True})
    assert store.event_count(invoice.invoice_id) == 1


def test_save_missing_invoice(store, invoice):
    with pytest.raises(KeyError):
        store.save_invoice(invoice)
