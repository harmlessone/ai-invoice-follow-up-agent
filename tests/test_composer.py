from invoice_agent.composer import ReminderComposer


def test_composes_factual_reminder(invoice):
    reminder = ReminderComposer("Demo Services").compose(invoice)
    assert "100.00 USD" in reminder.body
    assert invoice.invoice_id in reminder.subject
    assert reminder.correlation_id == "reminder:INV-001:1"
