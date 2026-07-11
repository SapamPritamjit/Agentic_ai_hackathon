"""SQLite schema for CampusOS local persistence."""

from __future__ import annotations

import json
import os
import sqlite3
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path

DB_PATH = Path(
    os.getenv(
        "CAMPUSOS_STREAMLIT_DB",
        Path(__file__).resolve().parent.parent / "data" / "campusos.db",
    )
)

SCHEMA = """
CREATE TABLE IF NOT EXISTS profiles (
    user_id TEXT PRIMARY KEY,
    name TEXT,
    university TEXT,
    city TEXT,
    course TEXT,
    monthly_budget REAL,
    career_goal TEXT,
    updated_at TEXT
);

CREATE TABLE IF NOT EXISTS agent_runs (
    id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL,
    task TEXT,
    summary TEXT,
    agents_json TEXT,
    formatted_json TEXT,
    created_at TEXT,
    FOREIGN KEY (user_id) REFERENCES profiles(user_id)
);

CREATE TABLE IF NOT EXISTS actions (
    id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL,
    text TEXT NOT NULL,
    category TEXT,
    agent TEXT,
    priority TEXT DEFAULT 'medium',
    due_date TEXT,
    completed INTEGER DEFAULT 0,
    icon TEXT,
    created_at TEXT
);

CREATE TABLE IF NOT EXISTS saved_items (
    id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL,
    item_type TEXT NOT NULL,
    title TEXT,
    payload_json TEXT,
    created_at TEXT
);

CREATE TABLE IF NOT EXISTS study_progress (
    user_id TEXT NOT NULL,
    week_key TEXT NOT NULL,
    completed INTEGER DEFAULT 0,
    notes TEXT,
    updated_at TEXT,
    PRIMARY KEY (user_id, week_key)
);

CREATE INDEX IF NOT EXISTS idx_actions_user ON actions(user_id);
CREATE INDEX IF NOT EXISTS idx_runs_user ON agent_runs(user_id);
"""


def init_db(path: Path | None = None) -> Path:
    db = path or DB_PATH
    db.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(db) as conn:
        conn.executescript(SCHEMA)
    return db


@contextmanager
def get_conn(path: Path | None = None):
    db = path or DB_PATH
    if not db.exists():
        init_db(db)
    conn = sqlite3.connect(db)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def now_iso() -> str:
    return datetime.utcnow().isoformat() + "Z"
