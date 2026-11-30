"""Stream events.jsonl into the running API on the shared simulated clock."""
from __future__ import annotations

import argparse
import json
import time
from collections.abc import Iterator
from datetime import datetime
from pathlib import Path
from typing import Any

import httpx

from gtm.clock import SharedClock
from gtm.config import ROOT, load_env, settings
from gtm.db import connect
from sim.generate import demo_couples

BATCH = 500
POLL_SECONDS = 0.25


def delivery_plan(events: list[dict[str, Any]]) -> Iterator[tuple[datetime, dict[str, Any]]]:
    """Keep the file's delivery order: an event can't arrive before the one ahead of it."""
    latest: datetime | None = None
    for event in events:
        at = datetime.fromisoformat(event["at"])
        latest = at if latest is None else max(latest, at)
        yield latest, event


def post(client: httpx.Client, events: list[dict[str, Any]]) -> None:
    for i in range(0, len(events), BATCH):
        client.post("/events", json=events[i:i + BATCH]).raise_for_status()


def replay(client: httpx.Client, clock: SharedClock, events: list[dict[str, Any]],
           live_start: datetime | None, speed: float) -> int:
    """Bulk-load everything before `live_start`, then stream the rest. With no `live_start`, load it all."""
    plan = list(delivery_plan(events))
    history = [e for at, e in plan if live_start is None or at < live_start]
    post(client, history)
    if live_start is None:
        return len(history)
    live = plan[len(history):]
    clock.set(live_start, speed)
    client.post("/machine/start").raise_for_status()
    sent = 0
    while sent < len(live):
        now, due = clock.now(), sent
        while due < len(live) and live[due][0] <= now:
            due += 1
        post(client, [e for _, e in live[sent:due]])
        sent = due
        client.post("/tick").raise_for_status()
        time.sleep(POLL_SECONDS)
    return len(plan)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--events", type=Path, default=ROOT / "data" / "events.jsonl")
    parser.add_argument("--api", default="http://127.0.0.1:8000")
    parser.add_argument("--speed", type=float, default=settings()["clock"]["demo_speed"],
                        help="simulated seconds per real second")
    parser.add_argument("--all", action="store_true", help="load everything at once, with no live window")
    args = parser.parse_args()
    load_env()
    import os

    token = os.environ.get("INGEST_TOKEN", "")
    headers = {"Authorization": f"Bearer {token}"} if token else {}
    events = [json.loads(line) for line in args.events.read_text(encoding="utf-8").splitlines()]
    start = None if args.all else datetime.fromisoformat(demo_couples()["live_start"])
    with httpx.Client(base_url=args.api, headers=headers, timeout=120) as client:
        total = replay(client, SharedClock(connect()), events, start, args.speed)
    print(f"Replayed {total:,} events")


if __name__ == "__main__":
    main()
