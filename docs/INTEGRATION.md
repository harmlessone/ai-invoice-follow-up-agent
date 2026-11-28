# Integration Boundaries

## Accounting provider

The signed webhook is a generic boundary. A real adapter must verify the provider's exact signing scheme, canonical fields, event timestamps, currency rules, credit notes, refunds and payment identifiers.

## Messaging provider

`ReminderSender` is the outbound port. A production implementation must enforce consent, templates, quiet hours, unsubscribe/suppression rules, timeouts, provider error classification and durable dead-letter handling.

## AI provider

The included classifier is deterministic and auditable. A future AI classifier must use structured outputs, confidence thresholds, prompt-injection defenses, content minimization and human escalation. It must never mark an invoice paid or authorize a financial action.
