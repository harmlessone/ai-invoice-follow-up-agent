from dataclasses import replace
from datetime import date

import pytest

from invoice_agent.models import InvoiceStatus
from invoice_agent.policy import ReminderPolicy


def test_not_overdue(invoice):
    assert ReminderPolicy().decide(invoice, invoice.due_date, None).reason == "not_overdue"


def test_overdue_sends(invoice):
    decision = ReminderPolicy().decide(invoice, date(2026, 1, 2), None)
    assert decision.send and not decision.escalate


def test_interval_blocks(invoice):
    decision = ReminderPolicy(interval_days=3).decide(invoice, date(2026, 1, 3), date(2026, 1, 2))
    assert decision.reason == "interval_not_elapsed"


def test_maximum_escalates(invoice):
    decision = ReminderPolicy(max_reminders=2).decide(
        replace(invoice, reminder_count=2), date(2026, 1, 3), None
    )
    assert decision.escalate


@pytest.mark.parametrize(
    "status",
    [InvoiceStatus.PAID, InvoiceStatus.DISPUTED, InvoiceStatus.ESCALATED],
)
def test_terminal_status_blocks(invoice, status):
    decision = ReminderPolicy().decide(replace(invoice, status=status), date(2026, 1, 3), None)
    assert not decision.send and not decision.escalate
