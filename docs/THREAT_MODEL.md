# Threat Model

| Risk | Included control | Remaining deployment work |
|---|---|---|
| Forged payment event | HMAC validation over the raw body | Provider-specific signing and secret rotation |
| Duplicate payment | Unique payment ID | Provider reconciliation and replay window |
| Overpayment or invalid amount | Decimal validation and balance checks | Credit-note and refund procedures |
| False “paid” reply | Human escalation; reply never marks invoice paid | Accounting-provider verification queue |
| Disputed invoice reminders | Dispute status pauses automation | Staff case ownership and SLA |
| Excessive contact | Reminder spacing and maximum count | Consent, quiet hours and suppression lists |
| Provider outage | Bounded retry and dead-letter handling | Durable queue, alerting and replay tools |
| Data leakage | Synthetic fixtures; no body logging | Encryption, roles, retention and DSR process |
| Prompt injection | Classifier executes no tools or instructions | Constrain future AI/tool access |

The reference implementation never moves money, issues refunds, confirms balances from free-text replies or contacts real customers.
