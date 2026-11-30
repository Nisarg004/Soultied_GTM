"""HTTP entry point. Soultied would POST the same JSON here that the simulator does."""
from __future__ import annotations

import hmac
import json
import os
import sqlite3
import threading
from typing import Any, Literal

from fastapi import Body, Depends, FastAPI, Header, HTTPException
from pydantic import BaseModel

from gtm.clock import SharedClock
from gtm.config import load_env
from gtm.consent import erase_user, is_erased, withdraw
from gtm.db import connect
from gtm.llm.base import get_provider
from gtm.pipeline import TickResult, tick
from gtm.schema import iso
from gtm.state import IngestResult, ingest, load_state


class Withdrawal(BaseModel):
    user_id: str
    channel: Literal["email", "push"] | None = None
    purpose: Literal["couple_updates", "offers"] | None = None


class Profile(BaseModel):
    name: str | None = None
    email: str | None = None
    colourway: int | None = None


def check_token(authorization: str = Header(default="")) -> None:
    token = os.environ.get("INGEST_TOKEN", "")
    if token and not hmac.compare_digest(authorization.encode(), f"Bearer {token}".encode()):
        raise HTTPException(status_code=401, detail="missing or wrong token")


def create_app(conn: sqlite3.Connection | None = None) -> FastAPI:
    load_env()
    db = conn or connect()
    clock = SharedClock(db)
    lock = threading.RLock()   # one SQLite connection shared by FastAPI's worker threads
    app = FastAPI(title="Soultied GTM machine", dependencies=[Depends(check_token)])
    app.state.db, app.state.lock, app.state.clock = db, lock, clock

    @app.get("/health")
    def health() -> dict[str, Any]:
        with lock:
            return {"ok": True, "now": clock.now().isoformat(), "simulated": clock.is_simulated()}

    @app.post("/events")
    def post_events(payload: Any = Body(...)) -> IngestResult:
        with lock:
            return ingest(db, payload if isinstance(payload, list) else [payload], clock.now())

    @app.get("/places/{place_id}")
    def get_place(place_id: str) -> dict[str, Any]:
        with lock:
            state = load_state(db, place_id)
        if state is None:
            raise HTTPException(status_code=404, detail="unknown place")
        return state.model_dump(mode="json")

    @app.post("/tick")
    def run_tick() -> TickResult:
        """One scan. The replay calls this all the time; in real use, run it hourly from cron."""
        with lock:
            return tick(db, get_provider(), clock.now(), clock)

    @app.post("/machine/start")
    def start_machine() -> dict[str, str]:
        """Mark when the machine went live, so the lift only counts couples who could have had nudges."""
        with lock, db:
            db.execute("INSERT OR IGNORE INTO kv (key, value) VALUES ('machine_started_at', ?)", (iso(clock.now()),))
            row = db.execute("SELECT value FROM kv WHERE key = 'machine_started_at'").fetchone()
        return {"machine_started_at": row["value"]}

    @app.get("/cards/{user_id}")
    def cards(user_id: str) -> list[dict[str, Any]]:
        """In-app cards for Soultied to show this user on their next visit."""
        with lock:
            rows = db.execute(
                "SELECT draft_id, trigger, content, sent_at FROM messages WHERE user_id = ? AND channel = 'in_app' "
                "AND status = 'sent' ORDER BY sent_at DESC", (user_id,)).fetchall()
        return [
            {"draft_id": r["draft_id"], "trigger": r["trigger"], "sent_at": r["sent_at"],
             **{k: v for k, v in json.loads(r["content"]).items() if k in {"card", "share_text", "link"}}}
            for r in rows
        ]

    @app.post("/consent/withdraw")
    def post_withdraw(body: Withdrawal) -> dict[str, int]:
        with lock:
            return {"cancelled": withdraw(db, body.user_id, clock.now(), body.channel, body.purpose)}

    @app.put("/profiles/{user_id}")
    def put_profile(user_id: str, body: Profile) -> dict[str, bool]:
        """A name, email and look for filling in messages. Used only on this computer, never in prompts."""
        with lock:
            if is_erased(db, user_id):
                raise HTTPException(status_code=410, detail="this user was erased")
            with db:
                db.execute(
                    "INSERT OR REPLACE INTO profiles (user_id, name, email, colourway) VALUES (?, ?, ?, ?)",
                    (user_id, body.name, body.email, body.colourway))
        return {"saved": True}

    @app.delete("/users/{user_id}")
    def delete_user(user_id: str) -> dict[str, int]:
        with lock:
            return {"places_closed": erase_user(db, user_id, clock.now())}

    return app
