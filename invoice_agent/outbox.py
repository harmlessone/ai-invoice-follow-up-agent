from __future__ import annotations

from dataclasses import dataclass, field

from .models import OutboundReminder


class ReminderSender:
    def send(self, reminder: OutboundReminder) -> None:
        raise NotImplementedError


@dataclass(slots=True)
class RecordingSender(ReminderSender):
    sent: list[OutboundReminder] = field(default_factory=list)

    def send(self, reminder: OutboundReminder) -> None:
        self.sent.append(reminder)


class ReliableOutbox:
    def __init__(self, sender: ReminderSender, max_attempts: int = 3) -> None:
        self.sender = sender
        self.max_attempts = max_attempts
        self.dead_letters: list[OutboundReminder] = []

    def deliver(self, reminder: OutboundReminder) -> bool:
        for _ in range(self.max_attempts):
            try:
                self.sender.send(reminder)
                return True
            except Exception:  # Provider boundary: retry, then preserve for review.
                continue
        self.dead_letters.append(reminder)
        return False
