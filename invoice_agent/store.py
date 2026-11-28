from __future__ import annotations

import json
import sqlite3
import threading
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path
from typing import Any

from .models import Invoice, InvoiceStatus, Payment, utc_now


class InvoiceStore:
    def __init__(self, path: str) -> None:
        self.path = path
        self._lock = threading.RLock()
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        self._initialize()

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.path, timeout=5)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA journal_mode=WAL")
        connection.execute("PRAGMA foreign_keys=ON")
        return connection

    def _initialize(self) -> None:
        with self._connect() as connection:
            connection.executescript(
                """
                CREATE TABLE IF NOT EXISTS invoices (
                    invoice_id TEXT PRIMARY KEY,
                    customer_id TEXT NOT NULL,
                    amount TEXT NOT NULL,
                    currency TEXT NOT NULL,
                    due_date TEXT NOT NULL,
                    status TEXT NOT NULL,
                    outstanding TEXT NOT NULL,
                    reminder_count INTEGER NOT NULL,
                    last_reminder_on TEXT,
                    created_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS processed_payments (
                    payment_id TEXT PRIMARY KEY,
                    invoice_id TEXT NOT NULL,
                    processed_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS processed_replies (
                    reply_id TEXT PRIMARY KEY,
                    processed_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    invoice_id TEXT NOT NULL,
                    event_type TEXT NOT NULL,
                    payload TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS idx_invoice_status ON invoices(status, due_date);
                CREATE INDEX IF NOT EXISTS idx_events_invoice ON events(invoice_id, id);
                """
            )

    def add_invoice(self, invoice: Invoice) -> None:
        with self._lock, self._connect() as connection:
            try:
                connection.execute(
                    "INSERT INTO invoices VALUES (?, ?, ?, ?, ?, ?, ?, ?, NULL, ?)",
                    (
                        invoice.invoice_id,
                        invoice.customer_id,
                        str(invoice.amount),
                        invoice.currency,
                        invoice.due_date.isoformat(),
                        invoice.status.value,
                        str(invoice.outstanding),
                        invoice.reminder_count,
                        invoice.created_at.isoformat(),
                    ),
                )
            except sqlite3.IntegrityError as exc:
                raise ValueError("invoice already exists") from exc

    def get_invoice(self, invoice_id: str) -> Invoice | None:
        with self._connect() as connection:
            row = connection.execute("SELECT * FROM invoices WHERE invoice_id = ?", (invoice_id,)).fetchone()
        return self._row_to_invoice(row) if row else None

    def list_actionable(self) -> list[tuple[Invoice, date | None]]:
        with self._connect() as connection:
            rows = connection.execute(
                "SELECT * FROM invoices WHERE status IN ('open', 'overdue') ORDER BY due_date, invoice_id"
            ).fetchall()
        return [
            (
                self._row_to_invoice(row),
                date.fromisoformat(row["last_reminder_on"]) if row["last_reminder_on"] else None,
            )
            for row in rows
        ]

    def save_invoice(self, invoice: Invoice, last_reminder_on: date | None = None) -> None:
        with self._lock, self._connect() as connection:
            result = connection.execute(
                """
                UPDATE invoices SET status=?, outstanding=?, reminder_count=?,
                    last_reminder_on=COALESCE(?, last_reminder_on)
                WHERE invoice_id=?
                """,
                (
                    invoice.status.value,
                    str(invoice.outstanding),
                    invoice.reminder_count,
                    last_reminder_on.isoformat() if last_reminder_on else None,
                    invoice.invoice_id,
                ),
            )
            if result.rowcount != 1:
                raise KeyError(invoice.invoice_id)

    def claim_payment(self, payment: Payment) -> bool:
        with self._lock, self._connect() as connection:
            try:
                connection.execute(
                    "INSERT INTO processed_payments VALUES (?, ?, ?)",
                    (payment.payment_id, payment.invoice_id, utc_now().isoformat()),
                )
            except sqlite3.IntegrityError:
                return False
        return True

    def payment_processed(self, payment_id: str) -> bool:
        with self._connect() as connection:
            row = connection.execute(
                "SELECT 1 FROM processed_payments WHERE payment_id = ?", (payment_id,)
            ).fetchone()
        return row is not None

    def claim_reply(self, reply_id: str) -> bool:
        with self._lock, self._connect() as connection:
            try:
                connection.execute(
                    "INSERT INTO processed_replies VALUES (?, ?)",
                    (reply_id, utc_now().isoformat()),
                )
            except sqlite3.IntegrityError:
                return False
        return True

    def append_event(self, invoice_id: str, event_type: str, payload: dict[str, Any]) -> None:
        with self._lock, self._connect() as connection:
            connection.execute(
                "INSERT INTO events(invoice_id, event_type, payload, created_at) VALUES (?, ?, ?, ?)",
                (invoice_id, event_type, json.dumps(payload, sort_keys=True), utc_now().isoformat()),
            )

    def event_count(self, invoice_id: str) -> int:
        with self._connect() as connection:
            row = connection.execute(
                "SELECT COUNT(*) AS count FROM events WHERE invoice_id = ?", (invoice_id,)
            ).fetchone()
        return int(row["count"])

    @staticmethod
    def _row_to_invoice(row: sqlite3.Row) -> Invoice:
        return Invoice(
            invoice_id=row["invoice_id"],
            customer_id=row["customer_id"],
            amount=Decimal(row["amount"]),
            currency=row["currency"],
            due_date=date.fromisoformat(row["due_date"]),
            status=InvoiceStatus(row["status"]),
            outstanding=Decimal(row["outstanding"]),
            reminder_count=row["reminder_count"],
            created_at=datetime.fromisoformat(row["created_at"]),
        )
