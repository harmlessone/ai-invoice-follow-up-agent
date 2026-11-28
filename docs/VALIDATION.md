# Validation Evidence

The automated suite checks:

- invoice, currency, decimal, outstanding-balance and timestamp validation
- production secret requirements
- reply classification and precedence
- reminder eligibility, spacing, terminal states and maximum-attempt escalation
- SQLite state, events and idempotency claims
- partial/full payment, duplicate payment, overpayment and dispute controls
- reply escalation and duplicate reply handling
- successful and failed outbound delivery
- API authentication, validation, security headers, rate and request-size limits
- signed webhook acceptance and forged/malformed webhook rejection

CI also runs formatting, linting, byte-compilation, production dependency auditing and a Docker build.

## Current verified result

- 61 automated tests passed
- 98.31% statement coverage
- Ruff lint and formatting checks passed
- Python byte-compilation passed
- the production dependency audit reported no known vulnerabilities

The Docker build is defined as a required GitHub Actions step. It is not claimed as locally verified because the local executor does not provide a Docker daemon.

## Evidence limits

Tests use synthetic invoices and a fictional company. They do not establish real accounting integration, payment accuracy, message delivery, privacy compliance, recovered revenue, reduced days-sales-outstanding or customer acceptance. Those claims require evidence from an authorized deployment.
