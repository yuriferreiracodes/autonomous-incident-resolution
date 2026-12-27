import json
import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path

from pydantic import BaseModel

from app.schemas import Incident, IncidentStatus, NewIncident

SCHEMA = """
CREATE TABLE IF NOT EXISTS incidents (
    id INTEGER PRIMARY KEY,
    source TEXT NOT NULL,
    fingerprint TEXT NOT NULL,
    title TEXT NOT NULL,
    message TEXT NOT NULL,
    evidence TEXT NOT NULL,
    status TEXT NOT NULL,
    occurrences INTEGER NOT NULL DEFAULT 1,
    first_seen TEXT NOT NULL,
    last_seen TEXT NOT NULL,
    analysis TEXT,
    analyzed_by TEXT,
    issue_draft TEXT,
    issue_url TEXT,
    error TEXT,
    thread_id TEXT
);
-- The same error can have only one incident that is not resolved
CREATE UNIQUE INDEX IF NOT EXISTS one_active_incident
    ON incidents (fingerprint) WHERE status != 'resolved';
"""

JSON_COLUMNS = ("evidence", "analysis", "issue_draft")


def _to_incident(row: sqlite3.Row) -> Incident:
    data = dict(row)
    for column in JSON_COLUMNS:
        if data[column] is not None:
            data[column] = json.loads(data[column])
    return Incident.model_validate(data)


class IncidentRepository:
    """All the SQL is here."""

    def __init__(self, path: Path):
        self._path = path
        with self._connect() as db:
            db.execute("PRAGMA journal_mode=WAL")
            db.executescript(SCHEMA)

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        # One connection per operation: safe when FastAPI uses many threads
        connection = sqlite3.connect(self._path)
        connection.row_factory = sqlite3.Row
        try:
            with connection:  # commit, or roll back on error
                yield connection
        finally:
            connection.close()

    def record(self, new: NewIncident) -> Incident:
        """Create an incident, or count one more occurrence of an active one."""
        now = datetime.now(UTC).isoformat()
        with self._connect() as db:
            row = db.execute(
                """
                INSERT INTO incidents
                    (source, fingerprint, title, message, evidence, status, first_seen, last_seen)
                VALUES (?, ?, ?, ?, ?, 'open', ?, ?)
                ON CONFLICT (fingerprint) WHERE status != 'resolved'
                DO UPDATE SET occurrences = occurrences + 1, last_seen = excluded.last_seen
                RETURNING *
                """,
                (
                    new.source,
                    new.fingerprint,
                    new.title,
                    new.message,
                    new.evidence.model_dump_json(),
                    now,
                    now,
                ),
            ).fetchone()
        return _to_incident(row)

    def list(self) -> list[Incident]:
        with self._connect() as db:
            rows = db.execute("SELECT * FROM incidents ORDER BY last_seen DESC LIMIT 100")
            return [_to_incident(row) for row in rows]

    def get(self, incident_id: int) -> Incident | None:
        with self._connect() as db:
            row = db.execute("SELECT * FROM incidents WHERE id = ?", (incident_id,)).fetchone()
        return _to_incident(row) if row else None

    def find_active(self, fingerprint: str) -> Incident | None:
        with self._connect() as db:
            row = db.execute(
                "SELECT * FROM incidents WHERE fingerprint = ? AND status != 'resolved'",
                (fingerprint,),
            ).fetchone()
        return _to_incident(row) if row else None

    def transition(
        self,
        incident_id: int,
        *,
        allowed: set[IncidentStatus],
        to: IncidentStatus,
        **fields: BaseModel | str | None,
    ) -> Incident | None:
        """Change the status only if the current one is allowed.

        Check and change happen in one SQL statement. If two people click at the same
        time, only one of them wins. The other one gets None.
        """
        values = {
            name: value.model_dump_json() if isinstance(value, BaseModel) else value
            for name, value in fields.items()
        }
        columns = "".join(f", {name} = ?" for name in values)
        marks = ", ".join("?" for _ in allowed)
        with self._connect() as db:
            row = db.execute(
                f"UPDATE incidents SET status = ?{columns} "
                f"WHERE id = ? AND status IN ({marks}) RETURNING *",
                (to, *values.values(), incident_id, *allowed),
            ).fetchone()
        return _to_incident(row) if row else None

    def fail_interrupted(self) -> None:
        """Work that was running when the app stopped will never finish."""
        with self._connect() as db:
            db.execute(
                """
                UPDATE incidents SET status = 'failed', error = CASE status
                    WHEN 'creating_issue' THEN
                        'The app stopped while it created the issue. Check GitHub before you retry.'
                    ELSE 'The app stopped during the analysis.'
                END
                WHERE status IN ('analyzing', 'creating_issue')
                """
            )
