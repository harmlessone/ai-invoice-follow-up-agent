# Security Policy

## Reporting

Do not open public issues containing customer data, payment details, credentials or exploitable information. Contact the repository owner privately with reproduction steps, impact and the affected commit.

## Included controls

- HMAC-SHA256 validation for raw webhook bodies
- Constant-time comparisons for API credentials
- Production startup failure for missing or weak secrets
- Idempotent payment and reply processing
- Decimal arithmetic and overpayment rejection
- Dispute and claimed-payment escalation instead of automatic financial decisions
- Request-size and rate limits
- Non-root, read-only container deployment
- Dependency audit in CI

## Operator responsibilities

The example is not a hosted financial service. Operators must provide TLS, access control, secret rotation, encrypted storage, audit-log review, monitoring, backups, data retention, incident response and applicable privacy/accounting controls.
