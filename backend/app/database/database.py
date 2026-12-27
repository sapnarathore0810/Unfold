"""SQLite persistence for the local Unfold backend."""

import sqlite3
from pathlib import Path
from typing import Any


SCHEMA = """
CREATE TABLE IF NOT EXISTS documents (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    original_filename TEXT NOT NULL,
    stored_filename TEXT NOT NULL,
    file_size INTEGER NOT NULL,
    mime_type TEXT NOT NULL,
    file_hash TEXT NOT NULL UNIQUE,
    upload_timestamp TEXT NOT NULL,
    updated_timestamp TEXT NOT NULL,
    document_type TEXT,
    page_count INTEGER,
    processing_status TEXT NOT NULL DEFAULT 'failed',
    review_status TEXT NOT NULL DEFAULT 'not_reviewed',
    processing_duration REAL,
    ocr_confidence REAL,
    original_text TEXT,
    original_extraction TEXT,
    corrected_extraction TEXT,
    validation_result TEXT,
    processing_result TEXT,
    safe_error TEXT
);
CREATE INDEX IF NOT EXISTS idx_documents_upload ON documents(upload_timestamp DESC);
CREATE INDEX IF NOT EXISTS idx_documents_type ON documents(document_type);
CREATE INDEX IF NOT EXISTS idx_documents_processing ON documents(processing_status);
CREATE INDEX IF NOT EXISTS idx_documents_review ON documents(review_status);
"""


class Database:
    def __init__(self, path: str | Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(str(self.path), timeout=30)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        return connection

    def initialize(self) -> None:
        with self.connect() as connection:
            connection.executescript(SCHEMA)
            columns = {row["name"] for row in connection.execute("PRAGMA table_info(documents)")}
            if "original_line_items" not in columns:
                connection.execute("ALTER TABLE documents ADD COLUMN original_line_items TEXT")
            if "corrected_line_items" not in columns:
                connection.execute("ALTER TABLE documents ADD COLUMN corrected_line_items TEXT")
            if "latest_extraction" not in columns:
                connection.execute("ALTER TABLE documents ADD COLUMN latest_extraction TEXT")
            if "latest_line_items" not in columns:
                connection.execute("ALTER TABLE documents ADD COLUMN latest_line_items TEXT")


def row_to_dict(row: sqlite3.Row | None) -> dict[str, Any] | None:
    return dict(row) if row is not None else None
