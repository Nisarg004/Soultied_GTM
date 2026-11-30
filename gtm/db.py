"""SQLite setup. Migrations are append-only: add a new entry, never edit an old one."""
from __future__ import annotations

import sqlite3
from pathlib import Path

from gtm.config import db_path

MIGRATIONS: list[str] = [
    """
    CREATE TABLE raw_events (
        key TEXT PRIMARY KEY, place_id TEXT, user_id TEXT NOT NULL, at TEXT NOT NULL,
        event TEXT NOT NULL, body TEXT NOT NULL
    );
    CREATE INDEX raw_place ON raw_events(place_id, at);
    CREATE INDEX raw_user ON raw_events(user_id);
    CREATE TABLE rejected_events (id INTEGER PRIMARY KEY, received_at TEXT NOT NULL, reason TEXT NOT NULL);
    CREATE TABLE place_state (place_id TEXT PRIMARY KEY, stage TEXT NOT NULL, created_at TEXT, body TEXT NOT NULL);
    CREATE TABLE anomalies (place_id TEXT NOT NULL, code TEXT NOT NULL, at TEXT NOT NULL,
        PRIMARY KEY (place_id, code, at));
    CREATE TABLE consent_ledger (
        id INTEGER PRIMARY KEY, user_id TEXT NOT NULL, channel TEXT NOT NULL, purpose TEXT NOT NULL,
        granted INTEGER NOT NULL, at TEXT NOT NULL, source TEXT NOT NULL
    );
    CREATE INDEX consent_user ON consent_ledger(user_id);
    CREATE TABLE profiles (user_id TEXT PRIMARY KEY, name TEXT, email TEXT, colourway INTEGER);
    CREATE TABLE erased_users (user_hash TEXT PRIMARY KEY, at TEXT NOT NULL);
    CREATE TABLE closed_places (place_id TEXT PRIMARY KEY, at TEXT NOT NULL);

    CREATE TABLE decisions (
        id INTEGER PRIMARY KEY, at TEXT NOT NULL, place_id TEXT NOT NULL, trigger TEXT NOT NULL,
        occurrence TEXT NOT NULL, role TEXT NOT NULL, phase TEXT NOT NULL, action TEXT NOT NULL,
        reason_code TEXT NOT NULL, channel TEXT, send_at TEXT, detail TEXT NOT NULL DEFAULT '{}'
    );
    CREATE INDEX decisions_place ON decisions(place_id, at);
    CREATE TABLE intents (
        place_id TEXT NOT NULL, trigger TEXT NOT NULL, occurrence TEXT NOT NULL, at TEXT NOT NULL,
        outcome TEXT NOT NULL, PRIMARY KEY (place_id, trigger, occurrence)
    );
    CREATE TABLE variants (
        id INTEGER PRIMARY KEY, cache_key TEXT NOT NULL, copy TEXT NOT NULL, provenance TEXT NOT NULL,
        created_at TEXT NOT NULL, retired INTEGER NOT NULL DEFAULT 0, retired_reason TEXT
    );
    CREATE INDEX variants_key ON variants(cache_key, retired);
    CREATE TABLE messages (
        id INTEGER PRIMARY KEY, place_id TEXT NOT NULL, trigger TEXT NOT NULL, occurrence TEXT NOT NULL,
        role TEXT NOT NULL, user_id TEXT NOT NULL, channel TEXT NOT NULL, send_at TEXT NOT NULL,
        expires_at TEXT NOT NULL, created_at TEXT NOT NULL, status TEXT NOT NULL,
        status_reason TEXT NOT NULL DEFAULT '', variant_id INTEGER, content TEXT NOT NULL,
        provenance TEXT NOT NULL, why TEXT NOT NULL, draft_id TEXT NOT NULL UNIQUE,
        card_path TEXT, approved_at TEXT, sent_at TEXT, deferred INTEGER NOT NULL DEFAULT 0,
        group_id TEXT NOT NULL
    );
    CREATE INDEX messages_status ON messages(status, send_at);
    CREATE INDEX messages_user ON messages(user_id, sent_at);
    CREATE INDEX messages_place ON messages(place_id);
    CREATE TABLE outbox (
        id INTEGER PRIMARY KEY, message_id INTEGER NOT NULL UNIQUE, channel TEXT NOT NULL,
        mode TEXT NOT NULL, at TEXT NOT NULL
    );
    CREATE TABLE founder_actions (
        id INTEGER PRIMARY KEY, wall_at REAL NOT NULL, kind TEXT NOT NULL, ref TEXT NOT NULL DEFAULT '',
        minutes REAL, channel TEXT
    );
    CREATE TABLE llm_usage (
        id INTEGER PRIMARY KEY, at TEXT NOT NULL, role TEXT NOT NULL, model TEXT NOT NULL,
        input_tokens INTEGER NOT NULL, output_tokens INTEGER NOT NULL, cost_usd REAL NOT NULL
    );
    CREATE TABLE clock (id INTEGER PRIMARY KEY CHECK (id = 1), sim_at TEXT NOT NULL, wall_at REAL NOT NULL,
        speed REAL NOT NULL, paused INTEGER NOT NULL);
    CREATE TABLE kv (key TEXT PRIMARY KEY, value TEXT NOT NULL);

    CREATE TABLE find_posts (
        id INTEGER PRIMARY KEY, source TEXT NOT NULL, url TEXT NOT NULL UNIQUE, text TEXT NOT NULL,
        seen_at TEXT NOT NULL, score TEXT, is_fixture INTEGER NOT NULL DEFAULT 0
    );
    CREATE TABLE find_drafts (
        id INTEGER PRIMARY KEY, kind TEXT NOT NULL, post_id INTEGER, draft_id TEXT NOT NULL UNIQUE,
        body TEXT NOT NULL, status TEXT NOT NULL, created_at TEXT NOT NULL
    );
    """,
]


def connect(path: Path | str | None = None) -> sqlite3.Connection:
    target = str(path) if path is not None else str(db_path())
    if target != ":memory:":
        Path(target).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(target, timeout=30, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA secure_delete=ON")
    migrate(conn)
    return conn


def migrate(conn: sqlite3.Connection) -> None:
    if conn.execute("PRAGMA user_version").fetchone()[0] >= len(MIGRATIONS):
        return
    conn.execute("BEGIN IMMEDIATE")
    try:
        done = conn.execute("PRAGMA user_version").fetchone()[0]
        for number, script in enumerate(MIGRATIONS[done:], start=done + 1):
            for statement in script.split(";"):
                if statement.strip():
                    conn.execute(statement)
            conn.execute(f"PRAGMA user_version = {number}")
        conn.commit()
    except BaseException:
        conn.rollback()
        raise
