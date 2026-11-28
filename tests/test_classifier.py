import pytest

from invoice_agent.classifier import ReplyClassifier
from invoice_agent.models import ReplyIntent


@pytest.mark.parametrize(
    "text,expected",
    [
        ("This amount is wrong", ReplyIntent.DISPUTE),
        ("Can I get a payment plan?", ReplyIntent.PAYMENT_PLAN),
        ("I need a human", ReplyIntent.HUMAN),
        ("I already paid", ReplyIntent.PAID),
        ("Thanks", ReplyIntent.UNKNOWN),
    ],
)
def test_classifies_reply(text, expected):
    assert ReplyClassifier().classify(text) == expected


def test_dispute_takes_precedence():
    assert ReplyClassifier().classify("paid but amount is wrong") == ReplyIntent.DISPUTE
