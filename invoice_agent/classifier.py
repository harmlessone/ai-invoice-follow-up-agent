from __future__ import annotations

import re

from .models import ReplyIntent


class ReplyClassifier:
    """Auditable reference classifier; replaceable by an approved AI provider."""

    def classify(self, text: str) -> ReplyIntent:
        words = set(re.findall(r"[a-z']+", text.casefold()))
        if words & {"dispute", "incorrect", "wrong", "overcharged"}:
            return ReplyIntent.DISPUTE
        if words & {"installment", "instalment", "plan", "extension"}:
            return ReplyIntent.PAYMENT_PLAN
        if words & {"human", "person", "agent", "representative"}:
            return ReplyIntent.HUMAN
        if words & {"paid", "settled", "transferred"}:
            return ReplyIntent.PAID
        return ReplyIntent.UNKNOWN
