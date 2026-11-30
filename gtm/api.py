"""HTTP entry point. Soultied would POST the same JSON here that the simulator does."""
from __future__ import annotations

import hmac
import os
import sqlite3
import threading
from typing import Any

from fastapi import Body, Depends, FastAPI, Header, HTTPException

from gtm.clock import SharedClock
from gtm.config import load_env
from gtm.db import connect
from gtm.state import IngestResult, ingest, load_state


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

    return app
