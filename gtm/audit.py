"""Log every decision to the database and to out/decisions.jsonl. Roles are logged, never user IDs."""
from __future__ import annotations

import json
import sqlite3
from datetime import datetime

from gtm import config
from gtm.policy import Decision
from gtm.schema import iso


def log_decision(conn: sqlite3.Connection, now: datetime, place_id: str, trigger: str, occurrence: str,
                 phase: str, decision: Decision, why: str = "") -> None:
    row = {
        "at": iso(now), "place_id": place_id, "trigger": trigger, "occurrence": occurrence,
        "role": decision.role, "phase": phase, "action": decision.action, "reason_code": decision.reason_code,
        "channel": decision.channel, "send_at": iso(decision.send_at) if decision.send_at else None,
        "detail": {"trail": decision.trail, "why": why},
    }
    conn.execute(
        "INSERT INTO decisions (at, place_id, trigger, occurrence, role, phase, action, reason_code, channel,"
        " send_at, detail) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (*[row[k] for k in ("at", "place_id", "trigger", "occurrence", "role", "phase", "action",
                            "reason_code", "channel", "send_at")], json.dumps(row["detail"])),
    )
    config.OUT.mkdir(parents=True, exist_ok=True)
    with (config.OUT / "decisions.jsonl").open("a", encoding="utf-8") as log:
        log.write(json.dumps(row) + "\n")


def log_outcome(conn: sqlite3.Connection, now: datetime, message: sqlite3.Row, phase: str, action: str,
                reason: str) -> None:
    """A step in one message's life after drafting: approved, cancelled, sent, and so on."""
    decision = Decision.model_construct(
        user_id="", role=message["role"], action=action, reason_code=reason, channel=message["channel"],
        send_at=None, deferred=False, trail=[],
    )
    log_decision(conn, now, message["place_id"], message["trigger"], message["occurrence"], phase, decision)
