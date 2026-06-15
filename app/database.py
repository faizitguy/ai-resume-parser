"""SQLite persistence for parsed resumes.

Uses the standard-library `sqlite3` for a zero-dependency, easy-to-read store.
`ResumeData` is serialized to JSON in the `data_json` column and rehydrated on
read, so the on-disk schema stays simple while the API still returns rich typed
objects.
"""

import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterator, Optional

from app.models import ResumeData, ResumeRecord
from app.utils.logger import logger

# data/resume_parser.db, resolved relative to the project root (parent of app/).
_DATA_DIR = Path(__file__).resolve().parent.parent / "data"
_DB_PATH = _DATA_DIR / "resume_parser.db"


@contextmanager
def _connect() -> Iterator[sqlite3.Connection]:
    """Yield a SQLite connection with row access by name, committing on success."""
    _DATA_DIR.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(_DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db() -> None:
    """Create the data directory and `resumes` table if they don't exist."""
    with _connect() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS resumes (
                document_id TEXT PRIMARY KEY,
                filename    TEXT NOT NULL,
                created_at  TEXT NOT NULL,
                data_json   TEXT NOT NULL
            )
            """
        )
    logger.info("Database ready at {}", _DB_PATH)


def save_resume(document_id: str, filename: str, data: ResumeData) -> None:
    """Persist one parsed resume.

    Args:
        document_id: Unique id for this extraction.
        filename: Original uploaded file name.
        data: The structured extraction to store.
    """
    created_at = datetime.now(timezone.utc).isoformat()
    with _connect() as conn:
        conn.execute(
            """
            INSERT OR REPLACE INTO resumes
                (document_id, filename, created_at, data_json)
            VALUES (?, ?, ?, ?)
            """,
            (document_id, filename, created_at, data.model_dump_json()),
        )
    logger.info("Saved resume {} ({}).", document_id, filename)


def get_resume(document_id: str) -> Optional[ResumeRecord]:
    """Fetch a stored resume by id.

    Args:
        document_id: The id returned at upload time.

    Returns:
        A `ResumeRecord`, or None if no row matches (the API turns None into 404).
    """
    with _connect() as conn:
        row = conn.execute(
            "SELECT document_id, filename, created_at, data_json "
            "FROM resumes WHERE document_id = ?",
            (document_id,),
        ).fetchone()

    if row is None:
        return None

    return ResumeRecord(
        document_id=row["document_id"],
        filename=row["filename"],
        status="success",
        data=ResumeData.model_validate_json(row["data_json"]),
        created_at=datetime.fromisoformat(row["created_at"]),
    )
