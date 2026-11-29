"""SQLite persistence for study sets."""

from __future__ import annotations

import json
import os
import sqlite3
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime, timezone

from .models import StudySet

SCHEMA = """
CREATE TABLE IF NOT EXISTS study_sets (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    title       TEXT NOT NULL,
    source_text TEXT NOT NULL,
    engine      TEXT NOT NULL,
    payload     TEXT NOT NULL,
    created_at  TEXT NOT NULL
);
"""


@dataclass
class StoredStudySet:
    """A study set as stored in the database."""

    id: int
    title: str
    source_text: str
    engine: str
    created_at: str
    study_set: StudySet

    @property
    def created_display(self) -> str:
        """Human-friendly timestamp, e.g. 'Nov 29, 2026 3:05 PM UTC'."""
        try:
            moment = datetime.fromisoformat(self.created_at)
        except ValueError:
            return self.created_at
        return moment.strftime("%b %d, %Y %I:%M %p UTC").replace(" 0", " ")


class StudySetRepository:
    """Saves, loads, lists and deletes study sets."""

    def __init__(self, database_path: str):
        self.database_path = database_path
        if database_path != ":memory:":
            directory = os.path.dirname(os.path.abspath(database_path))
            os.makedirs(directory, exist_ok=True)
        self._memory_connection = sqlite3.connect(":memory:", check_same_thread=False) if database_path == ":memory:" else None
        with self._connect() as connection:
            connection.executescript(SCHEMA)

    @contextmanager
    def _connect(self):
        """Yield a connection, commit on success, roll back on error, then close.

        ``with sqlite3.connect(...)`` only commits; it does NOT close the
        connection, which leaks file handles. This helper does both.
        """
        if self._memory_connection is not None:
            connection = self._memory_connection
            close_after = False
        else:
            connection = sqlite3.connect(self.database_path)
            close_after = True
        connection.row_factory = sqlite3.Row
        try:
            yield connection
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            if close_after:
                connection.close()

    def save(self, study_set: StudySet, source_text: str) -> int:
        """Insert a study set and return its new id."""
        created_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
        with self._connect() as connection:
            cursor = connection.execute(
                "INSERT INTO study_sets (title, source_text, engine, payload, created_at) VALUES (?, ?, ?, ?, ?)",
                (study_set.title, source_text, study_set.engine, json.dumps(study_set.payload()), created_at),
            )
            return int(cursor.lastrowid)

    def get(self, study_set_id: int) -> StoredStudySet | None:
        with self._connect() as connection:
            row = connection.execute("SELECT * FROM study_sets WHERE id = ?", (study_set_id,)).fetchone()
        return self._row_to_stored(row) if row else None

    def list_recent(self, limit: int = 50) -> list[StoredStudySet]:
        with self._connect() as connection:
            rows = connection.execute(
                "SELECT * FROM study_sets ORDER BY id DESC LIMIT ?", (limit,)
            ).fetchall()
        return [self._row_to_stored(row) for row in rows]

    def delete(self, study_set_id: int) -> bool:
        """Delete a study set. Returns True if a row was removed."""
        with self._connect() as connection:
            cursor = connection.execute("DELETE FROM study_sets WHERE id = ?", (study_set_id,))
            return cursor.rowcount > 0

    @staticmethod
    def _row_to_stored(row: sqlite3.Row) -> StoredStudySet:
        payload = json.loads(row["payload"])
        return StoredStudySet(
            id=row["id"],
            title=row["title"],
            source_text=row["source_text"],
            engine=row["engine"],
            created_at=row["created_at"],
            study_set=StudySet.from_payload(row["title"], row["engine"], payload),
        )
