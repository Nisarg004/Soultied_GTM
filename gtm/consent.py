"""Append-only consent ledger, withdrawal and erasure.

An event's consent snapshot only counts if it is the newest thing we know about that user.
An explicit withdrawal can only be undone by an explicit opt-in, never by a later event.
"""
from __future__ import annotations

import hashlib
import json
import sqlite3
from datetime import datetime
from pathlib import Path

from gtm import config
from gtm.config import settings
from gtm.schema import Event, iso

EVENT, USER = "event", "user"
QUEUED = ("pending", "approved")


def user_hash(user_id: str) -> str:
    return hashlib.sha256(f"soultied-erased:{user_id}".encode()).hexdigest()


def record(conn: sqlite3.Connection, user_id: str, channel: str, purpose: str, granted: bool,
           at: datetime, source: str) -> None:
    with conn:
        _append(conn, user_id, channel, purpose, granted, at, source)


def _append(conn: sqlite3.Connection, user_id: str, channel: str, purpose: str, granted: bool,
            at: datetime, source: str) -> None:
    conn.execute(
        "INSERT INTO consent_ledger (user_id, channel, purpose, granted, at, source) VALUES (?, ?, ?, ?, ?, ?)",
        (user_id, channel, purpose, int(granted), iso(at), source),
    )


def has_consent(conn: sqlite3.Connection, user_id: str, channel: str, purpose: str) -> bool:
    rows = conn.execute(
        "SELECT granted, source FROM consent_ledger WHERE user_id = ? AND channel = ? AND purpose = ? "
        "ORDER BY at, id", (user_id, channel, purpose),
    ).fetchall()
    granted = blocked = False
    for row in rows:
        if row["source"] == USER:
            granted = bool(row["granted"])
            blocked = not granted
        elif not blocked:
            granted = bool(row["granted"])
    return granted


def sync_from_event(conn: sqlite3.Connection, event: Event) -> None:
    """Record what this event says, unless we already hold something newer about the user."""
    newest = conn.execute("SELECT MAX(at) AS at FROM raw_events WHERE user_id = ?", (event.user_id,)).fetchone()["at"]
    if newest is not None and iso(event.at) < newest:
        return
    cfg = settings()["consent"]
    listed = event.meta.get("consent_purposes")
    for channel, allowed in (("email", event.consent.email), ("push", event.consent.push)):
        for purpose in cfg["purposes"]:
            if not allowed:
                granted = False
            elif isinstance(listed, list):
                granted = purpose in listed
            elif purpose in cfg["event_grants"]:
                granted = True
            else:
                continue   # the event says nothing about this purpose
            last = conn.execute(
                "SELECT granted FROM consent_ledger WHERE user_id = ? AND channel = ? AND purpose = ? AND source = ? "
                "ORDER BY at DESC, id DESC LIMIT 1", (event.user_id, channel, purpose, EVENT),
            ).fetchone()
            if last is None or bool(last["granted"]) != granted:
                _append(conn, event.user_id, channel, purpose, granted, event.at, EVENT)


def withdraw(conn: sqlite3.Connection, user_id: str, now: datetime,
             channel: str | None = None, purpose: str | None = None) -> int:
    """Withdraw consent and cancel the matching queued messages. Returns how many were cancelled."""
    cfg = settings()["consent"]
    channels = [channel] if channel else ["email", "push"]
    purposes = [purpose] if purpose else cfg["purposes"]
    triggers = [t for t, p in cfg["trigger_purpose"].items() if p in purposes]
    with conn:
        for c in channels:
            for p in purposes:
                _append(conn, user_id, c, p, False, now, USER)
        return conn.execute(
            "UPDATE messages SET status = 'cancelled', status_reason = 'consent_withdrawn' WHERE user_id = ? "
            f"AND status IN ({','.join('?' * len(QUEUED))}) AND channel IN ({','.join('?' * len(channels))}) "
            f"AND trigger IN ({','.join('?' * len(triggers))})",
            (user_id, *QUEUED, *channels, *triggers),
        ).rowcount


def is_erased(conn: sqlite3.Connection, user_id: str) -> bool:
    return conn.execute("SELECT 1 FROM erased_users WHERE user_hash = ?", (user_hash(user_id),)).fetchone() is not None


def is_closed(conn: sqlite3.Connection, place_id: str | None) -> bool:
    return conn.execute("SELECT 1 FROM closed_places WHERE place_id = ?", (place_id,)).fetchone() is not None


def erase_user(conn: sqlite3.Connection, user_id: str, now: datetime) -> int:
    """Delete everything about a user and shut down their places. Returns how many places closed.

    Their partner's messages name them, so each place's messages, events and decisions all go.
    A one-way hash of the user ID stays, so late events can't bring the user back.
    """
    from gtm.state import load_states, recompute

    seen = [r["place_id"] for r in conn.execute(
        "SELECT DISTINCT place_id FROM raw_events WHERE user_id = ? AND place_id IS NOT NULL "
        "UNION SELECT DISTINCT place_id FROM messages WHERE user_id = ?", (user_id, user_id))]
    states = load_states(conn, seen)
    # Someone who only tried to join a couple's room isn't a member, so that couple keeps their data.
    visited = [p for p in seen if p in states and user_id not in states[p].members() and states[p].members()]
    places = [p for p in seen if p not in visited]
    cards: list[str] = []
    with conn:
        conn.execute("INSERT OR IGNORE INTO erased_users (user_hash, at) VALUES (?, ?)", (user_hash(user_id), iso(now)))
        for place in places:
            conn.execute("INSERT OR IGNORE INTO closed_places (place_id, at) VALUES (?, ?)", (place, iso(now)))
            cards += [r["card_path"] for r in conn.execute(
                "SELECT card_path FROM messages WHERE place_id = ? AND card_path IS NOT NULL", (place,))]
            conn.execute("DELETE FROM outbox WHERE message_id IN (SELECT id FROM messages WHERE place_id = ?)", (place,))
            for table in ("messages", "decisions", "intents", "raw_events", "anomalies", "place_state"):
                conn.execute(f"DELETE FROM {table} WHERE place_id = ?", (place,))
        for table in ("raw_events", "consent_ledger", "profiles"):
            conn.execute(f"DELETE FROM {table} WHERE user_id = ?", (user_id,))
        for place in visited:
            recompute(conn, place)
    for card in map(Path, cards):
        if card.parent.name != "shared":   # shared cards have no name on them and belong to many places
            for path in (card, card.with_name(card.name.replace("-square", "-story"))):
                path.unlink(missing_ok=True)
    _scrub_decision_log(set(places))
    if not conn.in_transaction:
        conn.execute("PRAGMA wal_checkpoint(TRUNCATE)").fetchall()
    return len(places)


def _scrub_decision_log(places: set[str]) -> None:
    path = config.OUT / "decisions.jsonl"
    if path.exists():
        kept = [line for line in path.read_text(encoding="utf-8").splitlines()
                if json.loads(line)["place_id"] not in places]
        path.write_text("".join(line + "\n" for line in kept), encoding="utf-8")
