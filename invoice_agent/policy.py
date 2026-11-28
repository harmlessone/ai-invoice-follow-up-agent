from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta

from .models import Invoice, InvoiceStatus


@dataclass(frozen=True, slots=True)
class ReminderDecision:
    send: bool
    escalate: bool
    reason: str


@dataclass(frozen=True, slots=True)
class ReminderPolicy:
    max_reminders: int = 3
    interval_days: int = 3

    def decide(self, invoice: Invoice, today: date, last_reminder_on: date | None) -> ReminderDecision:
        if invoice.status in {InvoiceStatus.PAID, InvoiceStatus.DISPUTED, InvoiceStatus.ESCALATED}:
            return ReminderDecision(False, False, f"status_{invoice.status.value}")
        if invoice.due_date >= today:
            return ReminderDecision(False, False, "not_overdue")
        if invoice.reminder_count >= self.max_reminders:
            return ReminderDecision(False, True, "maximum_reminders_reached")
        if last_reminder_on and today < last_reminder_on + timedelta(days=self.interval_days):
            return ReminderDecision(False, False, "interval_not_elapsed")
        return ReminderDecision(True, False, "overdue_reminder_due")
