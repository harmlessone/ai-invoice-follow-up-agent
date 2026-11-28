from invoice_agent.composer import ReminderComposer
from invoice_agent.outbox import RecordingSender, ReliableOutbox, ReminderSender


class FailingSender(ReminderSender):
    def __init__(self):
        self.calls = 0

    def send(self, reminder):
        self.calls += 1
        raise RuntimeError("provider unavailable")


def test_delivery(invoice):
    sender = RecordingSender()
    reminder = ReminderComposer("Demo").compose(invoice)
    assert ReliableOutbox(sender).deliver(reminder)
    assert sender.sent == [reminder]


def test_dead_letter_after_retries(invoice):
    sender = FailingSender()
    outbox = ReliableOutbox(sender, max_attempts=2)
    reminder = ReminderComposer("Demo").compose(invoice)
    assert not outbox.deliver(reminder)
    assert sender.calls == 2
    assert outbox.dead_letters == [reminder]
