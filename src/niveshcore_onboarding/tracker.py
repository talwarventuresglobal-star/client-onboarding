"""SQLite-backed client onboarding tracker.

Stores operational metadata only. It does not store document files or verify
client identity, eligibility, suitability, or regulatory compliance.
"""
from __future__ import annotations

from datetime import date
from pathlib import Path
import sqlite3
from typing import Any

STAGES = (
    "new",
    "contacted",
    "documents_pending",
    "under_review",
    "completed",
    "on_hold",
)


def _validate_date(value: str | None, field: str) -> str | None:
    if value is None:
        return None
    if not isinstance(value, str):
        raise TypeError(f"{field} must be an ISO date string (YYYY-MM-DD)")
    try:
        return date.fromisoformat(value).isoformat()
    except ValueError as exc:
        raise ValueError(f"{field} must use YYYY-MM-DD format") from exc


class OnboardingTracker:
    """Manage prospect records, onboarding stages and checklist metadata."""

    def __init__(self, db_path: str | Path = "niveshcore_onboarding.sqlite3") -> None:
        self.db_path = str(db_path)
        if self.db_path != ":memory:":
            Path(self.db_path).expanduser().resolve().parent.mkdir(parents=True, exist_ok=True)
        self._initialize()

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.db_path)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        return connection

    def _initialize(self) -> None:
        with self._connect() as connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS leads (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    email TEXT,
                    phone TEXT,
                    status TEXT NOT NULL DEFAULT 'new'
                        CHECK (status IN (
                            'new', 'contacted', 'documents_pending',
                            'under_review', 'completed', 'on_hold'
                        )),
                    next_follow_up TEXT,
                    notes TEXT,
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                )
                """
            )
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS checklist_items (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    lead_id INTEGER NOT NULL,
                    label TEXT NOT NULL,
                    completed INTEGER NOT NULL DEFAULT 0 CHECK (completed IN (0, 1)),
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (lead_id) REFERENCES leads(id) ON DELETE CASCADE,
                    UNIQUE (lead_id, label)
                )
                """
            )

    @staticmethod
    def _validate_stage(status: str) -> str:
        if status not in STAGES:
            raise ValueError(f"status must be one of: {', '.join(STAGES)}")
        return status

    def add_lead(
        self,
        name: str,
        *,
        email: str | None = None,
        phone: str | None = None,
        next_follow_up: str | None = None,
        notes: str | None = None,
        status: str = "new",
    ) -> int:
        if not isinstance(name, str) or not name.strip():
            raise ValueError("name is required")
        status = self._validate_stage(status)
        follow_up = _validate_date(next_follow_up, "next_follow_up")
        with self._connect() as connection:
            cursor = connection.execute(
                """
                INSERT INTO leads (name, email, phone, status, next_follow_up, notes)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (name.strip(), email, phone, status, follow_up, notes),
            )
            return int(cursor.lastrowid)

    def list_leads(self, *, status: str | None = None) -> list[dict[str, Any]]:
        query = "SELECT * FROM leads"
        values: tuple[Any, ...] = ()
        if status is not None:
            status = self._validate_stage(status)
            query += " WHERE status = ?"
            values = (status,)
        query += " ORDER BY id"
        with self._connect() as connection:
            rows = connection.execute(query, values).fetchall()
            return [dict(row) for row in rows]

    def get_lead(self, lead_id: int) -> dict[str, Any]:
        with self._connect() as connection:
            row = connection.execute(
                "SELECT * FROM leads WHERE id = ?", (lead_id,)
            ).fetchone()
        if row is None:
            raise KeyError(f"lead {lead_id} was not found")
        return dict(row)

    def update_status(self, lead_id: int, status: str) -> None:
        status = self._validate_stage(status)
        with self._connect() as connection:
            cursor = connection.execute(
                "UPDATE leads SET status = ? WHERE id = ?", (status, lead_id)
            )
            if cursor.rowcount == 0:
                raise KeyError(f"lead {lead_id} was not found")

    def set_follow_up(self, lead_id: int, follow_up: str | None) -> None:
        value = _validate_date(follow_up, "follow_up")
        with self._connect() as connection:
            cursor = connection.execute(
                "UPDATE leads SET next_follow_up = ? WHERE id = ?",
                (value, lead_id),
            )
            if cursor.rowcount == 0:
                raise KeyError(f"lead {lead_id} was not found")

    def add_checklist_item(self, lead_id: int, label: str) -> int:
        if not isinstance(label, str) or not label.strip():
            raise ValueError("checklist label is required")
        with self._connect() as connection:
            exists = connection.execute(
                "SELECT 1 FROM leads WHERE id = ?", (lead_id,)
            ).fetchone()
            if exists is None:
                raise KeyError(f"lead {lead_id} was not found")
            try:
                cursor = connection.execute(
                    "INSERT INTO checklist_items (lead_id, label) VALUES (?, ?)",
                    (lead_id, label.strip()),
                )
            except sqlite3.IntegrityError as exc:
                raise ValueError("that checklist item already exists for this lead") from exc
            return int(cursor.lastrowid)

    def get_checklist(self, lead_id: int) -> list[dict[str, Any]]:
        self.get_lead(lead_id)
        with self._connect() as connection:
            rows = connection.execute(
                """
                SELECT id, lead_id, label, completed, created_at
                FROM checklist_items WHERE lead_id = ? ORDER BY id
                """,
                (lead_id,),
            ).fetchall()
            return [dict(row) for row in rows]

    def set_checklist_item(
        self, lead_id: int, item_id: int, *, completed: bool = True
    ) -> None:
        with self._connect() as connection:
            cursor = connection.execute(
                """
                UPDATE checklist_items SET completed = ?
                WHERE id = ? AND lead_id = ?
                """,
                (1 if completed else 0, item_id, lead_id),
            )
            if cursor.rowcount == 0:
                raise KeyError(f"checklist item {item_id} was not found for lead {lead_id}")

    def due_followups(self, *, as_of: str | None = None) -> list[dict[str, Any]]:
        cutoff = _validate_date(as_of, "as_of") or date.today().isoformat()
        with self._connect() as connection:
            rows = connection.execute(
                """
                SELECT * FROM leads
                WHERE next_follow_up IS NOT NULL
                  AND next_follow_up <= ?
                  AND status != 'completed'
                ORDER BY next_follow_up, id
                """,
                (cutoff,),
            ).fetchall()
            return [dict(row) for row in rows]
