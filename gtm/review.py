"""What the founder does in the queue: approve, edit and approve, or reject. Also tracks the time it takes."""
from __future__ import annotations

import json
import sqlite3
import time
from datetime import datetime
from typing import Any

from pydantic import BaseModel

from gtm.audit import log_outcome
from gtm.clock import SharedClock
from gtm.config import settings
from gtm.factory import Message, edited_problems, retire_variant
from gtm.pipeline import dispatch, sync_demo_pause
from gtm.schema import iso
from gtm.state import load_state
from gtm.triggers import PRIORITY

COPY_REASONS = {"off_brand", "too_pushy", "unclear", "factually_wrong"}   # these mean the words are wrong


class QueuedMessage(BaseModel):
    id: int
    group_id: str
    place_id: str
    trigger: str
    role: str
    user_id: str
    channel: str
    send_at: datetime
    created_at: datetime
    why: str
    content: Message
    provenance: dict[str, Any]
    card_path: str | None
    variant_id: int | None
    deferred: bool


class QueuedGroup(BaseModel):
    """One moment for one couple: a message for one partner or for both."""

    group_id: str
    place_id: str
    trigger: str
    why: str
    messages: list[QueuedMessage]


def queue(conn: sqlite3.Connection) -> list[QueuedGroup]:
    groups: dict[str, QueuedGroup] = {}
    for row in conn.execute("SELECT * FROM messages WHERE status = 'pending' ORDER BY created_at, id"):
        data = dict(row) | {"content": json.loads(row["content"]), "provenance": json.loads(row["provenance"])}
        m = QueuedMessage.model_validate(data)
        groups.setdefault(m.group_id, QueuedGroup(
            group_id=m.group_id, place_id=m.place_id, trigger=m.trigger, why=m.why, messages=[])).messages.append(m)
    return sorted(groups.values(), key=lambda g: PRIORITY.index(g.trigger))


def log_action(conn: sqlite3.Connection, kind: str, ref: str = "", minutes: float | None = None,
               channel: str | None = None) -> None:
    with conn:
        conn.execute("INSERT INTO founder_actions (wall_at, kind, ref, minutes, channel) VALUES (?, ?, ?, ?, ?)",
                     (time.time(), kind, ref, minutes, channel))


def founder_minutes(conn: sqlite3.Connection) -> dict[str, float]:
    """Review time comes from the gaps between clicks (long breaks don't count). Find time is logged by hand."""
    cap = settings()["approval"]["minutes_gap_cap"] * 60
    walls = [r["wall_at"] for r in conn.execute(
        "SELECT wall_at FROM founder_actions WHERE minutes IS NULL ORDER BY wall_at")]
    review = sum(b - a for a, b in zip(walls, walls[1:]) if b - a <= cap) / 60
    logged = conn.execute("SELECT COALESCE(SUM(minutes), 0) AS m FROM founder_actions").fetchone()["m"]
    return {"review": review, "find": float(logged)}


def approve(conn: sqlite3.Connection, group_ids: list[str], now: datetime,
            edits: dict[int, dict[str, str]] | None = None, clock: SharedClock | None = None) -> list[str]:
    """Approve whole groups. If an edit fails the guard, nothing is approved and the problems come back."""
    edits = edits or {}
    changed: dict[int, tuple[Message, dict[str, Any]]] = {}
    for message_id, fields in edits.items():
        row = conn.execute("SELECT * FROM messages WHERE id = ? AND status = 'pending'", (message_id,)).fetchone()
        if row is None:
            return ["no_longer_waiting"]
        allowed = {k: v for k, v in fields.items() if k in {"subject", "text", "share_text", "card"}}
        message = Message.model_validate_json(row["content"]).model_copy(update=allowed)
        state = load_state(conn, row["place_id"])
        problems = edited_problems(message, state.country_of(row["user_id"]) if state else None)
        if problems:
            return problems
        changed[message_id] = (message, json.loads(row["provenance"]) | {"edited_by_founder": True})
    with conn:
        for message_id, (message, provenance) in changed.items():
            conn.execute("UPDATE messages SET content = ?, provenance = ? WHERE id = ? AND status = 'pending'",
                         (message.model_dump_json(), json.dumps(provenance), message_id))
        for group_id in group_ids:
            rows = conn.execute("SELECT * FROM messages WHERE group_id = ? AND status = 'pending'", (group_id,)).fetchall()
            for row in rows:
                conn.execute("UPDATE messages SET status = 'approved', approved_at = ? WHERE id = ?", (iso(now), row["id"]))
                log_outcome(conn, now, row, "approval", "approved", "edited" if row["id"] in changed else "as_written")
    log_action(conn, "approve", ",".join(group_ids))
    dispatch(conn, now)
    sync_demo_pause(conn, clock)
    return []


def reject(conn: sqlite3.Connection, group_id: str, reason: str, now: datetime,
           clock: SharedClock | None = None) -> None:
    """If the reason is about the wording, that variant is retired so it's never used again."""
    if reason not in settings()["approval"]["reject_reasons"]:
        raise ValueError(f"unknown reason: {reason}")
    rows = conn.execute("SELECT * FROM messages WHERE group_id = ? AND status = 'pending'", (group_id,)).fetchall()
    with conn:
        for row in rows:
            conn.execute("UPDATE messages SET status = 'rejected', status_reason = ? WHERE id = ?", (reason, row["id"]))
            log_outcome(conn, now, row, "approval", "rejected", reason)
    if reason in COPY_REASONS:
        for variant_id in {row["variant_id"] for row in rows if row["variant_id"]}:
            retire_variant(conn, variant_id, reason)
    log_action(conn, "reject", group_id)
    sync_demo_pause(conn, clock)
