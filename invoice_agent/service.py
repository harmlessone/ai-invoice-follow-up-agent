from __future__ import annotations

from dataclasses import replace
from datetime import date
from decimal import Decimal

from .classifier import ReplyClassifier
from .composer import ReminderComposer
from .models import Invoice, InvoiceStatus, Payment, ProcessingSummary, ReplyIntent
from .outbox import ReliableOutbox
from .policy import ReminderPolicy
from .store import InvoiceStore


class InvoiceService:
    def __init__(
        self,
        store: InvoiceStore,
        policy: ReminderPolicy,
        composer: ReminderComposer,
        classifier: ReplyClassifier,
        outbox: ReliableOutbox,
    ) -> None:
        self.store = store
        self.policy = policy
        self.composer = composer
        self.classifier = classifier
        self.outbox = outbox

    def create_invoice(self, invoice: Invoice) -> Invoice:
        self.store.add_invoice(invoice)
        self.store.append_event(invoice.invoice_id, "invoice_created", {"currency": invoice.currency})
        return invoice

    def record_payment(self, payment: Payment) -> tuple[Invoice, bool]:
        invoice = self._require_invoice(payment.invoice_id)
        if self.store.payment_processed(payment.payment_id):
            return invoice, True
        if invoice.status == InvoiceStatus.DISPUTED:
            raise ValueError("disputed invoice requires human reconciliation")
        if payment.amount > invoice.outstanding:
            raise ValueError("payment exceeds outstanding balance")
        if not self.store.claim_payment(payment):
            return self._require_invoice(payment.invoice_id), True
        outstanding = invoice.outstanding - payment.amount
        status = InvoiceStatus.PAID if outstanding == Decimal("0") else invoice.status
        updated = replace(invoice, outstanding=outstanding, status=status)
        self.store.save_invoice(updated)
        self.store.append_event(
            invoice.invoice_id,
            "payment_recorded",
            {"payment_id": payment.payment_id, "amount": str(payment.amount), "status": status.value},
        )
        return updated, False

    def process_reply(self, invoice_id: str, reply_id: str, text: str) -> tuple[ReplyIntent, bool]:
        invoice = self._require_invoice(invoice_id)
        if not self.store.claim_reply(reply_id):
            return self.classifier.classify(text), True
        intent = self.classifier.classify(text)
        if intent == ReplyIntent.DISPUTE:
            updated = replace(invoice, status=InvoiceStatus.DISPUTED)
            self.store.save_invoice(updated)
        elif intent in {ReplyIntent.PAID, ReplyIntent.PAYMENT_PLAN, ReplyIntent.HUMAN}:
            updated = replace(invoice, status=InvoiceStatus.ESCALATED)
            self.store.save_invoice(updated)
        self.store.append_event(
            invoice_id,
            "reply_processed",
            {"reply_id": reply_id, "intent": intent.value},
        )
        return intent, False

    def run_follow_up(self, today: date) -> ProcessingSummary:
        evaluated = reminders = escalations = 0
        for invoice, last_reminder_on in self.store.list_actionable():
            evaluated += 1
            decision = self.policy.decide(invoice, today, last_reminder_on)
            if decision.escalate:
                updated = replace(invoice, status=InvoiceStatus.ESCALATED)
                self.store.save_invoice(updated)
                self.store.append_event(invoice.invoice_id, "invoice_escalated", {"reason": decision.reason})
                escalations += 1
            elif decision.send:
                reminder = self.composer.compose(invoice)
                if self.outbox.deliver(reminder):
                    updated = replace(
                        invoice,
                        status=InvoiceStatus.OVERDUE,
                        reminder_count=invoice.reminder_count + 1,
                    )
                    self.store.save_invoice(updated, last_reminder_on=today)
                    self.store.append_event(
                        invoice.invoice_id,
                        "reminder_sent",
                        {"correlation_id": reminder.correlation_id},
                    )
                    reminders += 1
                else:
                    self.store.append_event(
                        invoice.invoice_id,
                        "reminder_delivery_failed",
                        {"correlation_id": reminder.correlation_id},
                    )
        return ProcessingSummary(evaluated, reminders, escalations)

    def _require_invoice(self, invoice_id: str) -> Invoice:
        invoice = self.store.get_invoice(invoice_id)
        if invoice is None:
            raise KeyError(invoice_id)
        return invoice
