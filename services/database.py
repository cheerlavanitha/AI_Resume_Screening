"""
Lightweight SQLite persistence layer. Stores screening sessions, the
job description used, each candidate's scores/recommendation, and a
timestamp — for basic history/audit purposes. Resume files themselves
are never persisted here (they're deleted after processing).
"""

import json
import sqlite3
from datetime import datetime

from config import DATABASE_PATH

SCHEMA = """
CREATE TABLE IF NOT EXISTS screening_sessions (
    session_id TEXT PRIMARY KEY,
    job_description TEXT NOT NULL,
    jd_analysis TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS candidates (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id TEXT NOT NULL,
    rank INTEGER NOT NULL,
    candidate_name TEXT,
    email TEXT,
    overall_score REAL,
    recommendation TEXT,
    data_json TEXT NOT NULL,
    created_at TEXT NOT NULL,
    FOREIGN KEY (session_id) REFERENCES screening_sessions(session_id)
);
"""


def get_connection():
    conn = sqlite3.connect(DATABASE_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_connection()
    try:
        conn.executescript(SCHEMA)
        conn.commit()
    finally:
        conn.close()


def save_screening_session(session_id: str, job_description: str, jd_analysis: dict, candidates: list):
    conn = get_connection()
    try:
        now = datetime.utcnow().isoformat()
        conn.execute(
            "INSERT OR REPLACE INTO screening_sessions (session_id, job_description, jd_analysis, created_at) "
            "VALUES (?, ?, ?, ?)",
            (session_id, job_description, json.dumps(jd_analysis), now),
        )
        conn.execute("DELETE FROM candidates WHERE session_id = ?", (session_id,))
        for c in candidates:
            conn.execute(
                "INSERT INTO candidates (session_id, rank, candidate_name, email, overall_score, "
                "recommendation, data_json, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    session_id,
                    c.get("rank"),
                    c.get("name"),
                    c.get("email"),
                    c.get("scores", {}).get("overall"),
                    c.get("scores", {}).get("recommendation"),
                    json.dumps(c, default=str),
                    now,
                ),
            )
        conn.commit()
    finally:
        conn.close()


def get_session(session_id: str):
    conn = get_connection()
    try:
        row = conn.execute(
            "SELECT * FROM screening_sessions WHERE session_id = ?", (session_id,)
        ).fetchone()
        return dict(row) if row else None
    finally:
        conn.close()
