# Operations Guide

## Health and monitoring

- `GET /health/live` confirms process responsiveness.
- `GET /health/ready` confirms the local data directory can be prepared.
- Monitor signature failures, rejected payments, reminder volume, escalation age, dead letters, database capacity and backup freshness.

Never log reminder bodies, API keys, customer contact details or complete invoice data.

## Scheduler

Call `POST /follow-up/run?today=YYYY-MM-DD` from an authenticated scheduler. A production system should use a durable job platform, distributed lock and one run identifier per schedule. Repeated runs are policy-safe because the reminder date and count are stored.

## Recovery

Use SQLite-aware snapshots and test restoration. For multiple application replicas, move invoice state, rate limits and the outbox to shared managed services.

## Incident response

1. Disable affected webhooks or outbound providers.
2. Rotate compromised credentials.
3. Pause follow-up jobs.
4. Reconcile payment and reminder events against the accounting system.
5. Restore only after idempotency, suppression and access controls are verified.
