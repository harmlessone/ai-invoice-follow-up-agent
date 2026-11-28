# AI Invoice and Payment Follow-up Agent

A risk-controlled, provider-neutral portfolio project for invoice lifecycle tracking, overdue reminders, payment reconciliation, reply classification, dispute handling and human escalation.

The repository uses a fictional company and synthetic identifiers. It contains no client invoices, real customer contacts, payment credentials, external messaging calls or claims of recovered revenue.

## What it demonstrates

- Validated invoice and payment domain models using decimal arithmetic
- Signed payment webhooks and idempotent payment reconciliation
- A transparent reply classifier for paid, disputed, payment-plan and human-support messages
- Policy-driven overdue reminders with configurable spacing and maximum attempts
- Automatic escalation after the reminder limit
- Immediate pause for disputes and human-review situations
- SQLite invoice state and auditable lifecycle events
- Bounded outbound retries with dead-letter behavior
- Authenticated APIs with rate limits, body-size limits, request IDs and security headers
- Non-root, read-only Docker packaging and an automated CI quality gate

## Architecture

```mermaid
flowchart TD
    A[Invoice API] --> B[Invoice service]
    C[Signed payment webhook] --> B
    D[Reply classifier] --> B
    B --> E[Reminder policy]
    B --> F[SQLite state and audit]
    B --> G[Reliable outbound adapter]
    G --> H[Email or WhatsApp boundary]
```

The included sender only records reminder messages. A production messaging adapter, accounting connector and scheduler belong behind the documented integration boundaries.

## Run locally

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
cp .env.example .env
uvicorn main:app --reload
```

Open `http://127.0.0.1:8000/docs` in development.

Create a synthetic invoice:

```bash
curl -X POST http://127.0.0.1:8000/invoices \
  -H 'Content-Type: application/json' \
  -d '{"invoice_id":"INV-DEMO-1","customer_id":"CUSTOMER-DEMO","amount":"250.00","currency":"USD","due_date":"2026-01-01"}'
```

## Quality checks

The verified local quality gate currently reports 61 passing tests, 98.31% statement coverage, clean Ruff and byte-compilation checks, and no known vulnerabilities in the production dependency set. GitHub Actions also requires a Docker build because the local executor does not provide a Docker daemon.

```bash
ruff check .
ruff format --check .
python -m pytest -q --cov=invoice_agent --cov-report=term-missing --cov-fail-under=90
python -m compileall -q invoice_agent main.py tests
pip-audit -r requirements.txt -s osv
docker build -t ai-invoice-follow-up-agent .
```

## Production boundaries

Before using real invoice or customer data:

1. Connect an authorized accounting provider with provider-specific reconciliation rules.
2. Replace the recording sender with approved email or WhatsApp adapters.
3. Add consent, suppression, quiet-hour and jurisdiction-specific communication controls.
4. Use managed secrets, TLS, role-based access, encryption and a retention schedule.
5. Replace the local scheduler, rate limiter, outbox and SQLite database for multiple replicas.
6. Add staff ownership and an SLA for disputes, payment plans and claimed payments.
7. Obtain legal/accounting review before automating financial communications.

See [Security](SECURITY.md), [Threat model](docs/THREAT_MODEL.md), [Operations](docs/OPERATIONS.md), [Integration boundary](docs/INTEGRATION.md) and [Validation](docs/VALIDATION.md).
