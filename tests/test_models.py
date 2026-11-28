from datetime import datetime
from decimal import Decimal

import pytest

from invoice_agent.models import Invoice, Payment


def make_invoice(**overrides):
    from datetime import date

    values = {
        "invoice_id": "INV-1",
        "customer_id": "C-1",
        "amount": Decimal("10"),
        "currency": "usd",
        "due_date": date(2026, 1, 1),
    } | overrides
    return Invoice(**values)


def test_invoice_normalizes_currency_and_outstanding():
    invoice = make_invoice()
    assert invoice.currency == "USD"
    assert invoice.outstanding == Decimal("10")


@pytest.mark.parametrize(
    "overrides,match",
    [
        ({"invoice_id": ""}, "required"),
        ({"customer_id": ""}, "required"),
        ({"amount": Decimal("0")}, "positive"),
        ({"currency": "US"}, "three-letter"),
        ({"outstanding": Decimal("11")}, "between"),
        ({"created_at": datetime(2026, 1, 1)}, "timezone"),
    ],
)
def test_invoice_validation(overrides, match):
    with pytest.raises(ValueError, match=match):
        make_invoice(**overrides)


def test_payment_validation():
    with pytest.raises(ValueError, match="positive"):
        Payment("P-1", "INV-1", Decimal("0"))
    with pytest.raises(ValueError, match="required"):
        Payment("", "INV-1", Decimal("1"))
    with pytest.raises(ValueError, match="timezone"):
        Payment("P-1", "INV-1", Decimal("1"), datetime(2026, 1, 1))
