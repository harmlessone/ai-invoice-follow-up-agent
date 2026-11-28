from __future__ import annotations

from .models import Invoice, OutboundReminder


class ReminderComposer:
    def __init__(self, company_name: str) -> None:
        self.company_name = company_name

    def compose(self, invoice: Invoice) -> OutboundReminder:
        amount = f"{invoice.outstanding:.2f} {invoice.currency}"
        return OutboundReminder(
            invoice_id=invoice.invoice_id,
            customer_id=invoice.customer_id,
            subject=f"Invoice {invoice.invoice_id} payment reminder",
            body=(
                f"This is a reminder from {self.company_name} that invoice {invoice.invoice_id} "
                f"has an outstanding balance of {amount}. If you have paid or need help, reply "
                "so a team member can review it."
            ),
            correlation_id=f"reminder:{invoice.invoice_id}:{invoice.reminder_count + 1}",
        )
