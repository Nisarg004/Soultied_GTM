"""Time sources. Everything else receives `now` as an argument."""
from __future__ import annotations

import sqlite3
import time
from collections.abc import Callable
from datetime import datetime, timedelta, timezone

from gtm.schema import from_iso, iso


class RealClock:
    def now(self) -> datetime:
        return datetime.now(timezone.utc)


class SimClock:
    """Simulated time that runs `speed` times faster than the wall clock."""

    def __init__(self, start: datetime, speed: float = 1.0, wall: Callable[[], float] = time.time) -> None:
        self._sim = start
        self._speed = speed
        self._wall = wall
        self._since = wall()
        self._paused = False

    def now(self) -> datetime:
        if self._paused:
            return self._sim
        return self._sim + timedelta(seconds=(self._wall() - self._since) * self._speed)

    def pause(self) -> None:
        self._sim, self._paused = self.now(), True

    def resume(self) -> None:
        if self._paused:
            self._since, self._paused = self._wall(), False


class SharedClock:
    """A SimClock stored in SQLite, so the API, replay and console agree on the time.

    With no stored clock it is the real clock, which is what production uses.
    """

    def __init__(self, conn: sqlite3.Connection, wall: Callable[[], float] = time.time) -> None:
        self._conn = conn
        self._wall = wall

    def _row(self) -> sqlite3.Row | None:
        return self._conn.execute("SELECT sim_at, wall_at, speed, paused FROM clock WHERE id = 1").fetchone()

    def is_simulated(self) -> bool:
        return self._row() is not None

    def paused(self) -> bool:
        row = self._row()
        return bool(row and row["paused"])

    def now(self) -> datetime:
        row = self._row()
        if row is None:
            return datetime.fromtimestamp(self._wall(), timezone.utc)
        base = from_iso(row["sim_at"])
        if row["paused"]:
            return base
        return base + timedelta(seconds=(self._wall() - row["wall_at"]) * row["speed"])

    def set(self, at: datetime, speed: float, paused: bool = False) -> None:
        with self._conn:
            self._conn.execute(
                "INSERT INTO clock (id, sim_at, wall_at, speed, paused) VALUES (1, ?, ?, ?, ?) "
                "ON CONFLICT(id) DO UPDATE SET sim_at=excluded.sim_at, wall_at=excluded.wall_at, "
                "speed=excluded.speed, paused=excluded.paused",
                (iso(at), self._wall(), speed, int(paused)),
            )

    def pause(self) -> None:
        row = self._row()
        if row and not row["paused"]:
            self.set(self.now(), row["speed"], paused=True)

    def resume(self) -> None:
        row = self._row()
        if row and row["paused"]:
            self.set(from_iso(row["sim_at"]), row["speed"], paused=False)
