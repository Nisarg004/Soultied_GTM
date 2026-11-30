"""Load the fictional demo couples' names. Real names would come from Soultied, not from events."""
from __future__ import annotations

from gtm.config import load_env
from gtm.db import connect
from sim.generate import demo_couples


def main() -> None:
    load_env()
    conn = connect()
    rows = [(p["user_id"], p["name"], p["colourway"]) for c in demo_couples()["couples"] for p in c["profiles"]]
    with conn:
        conn.executemany("INSERT OR REPLACE INTO profiles (user_id, name, colourway) VALUES (?, ?, ?)", rows)
    print(f"Loaded {len(rows)} fictional profiles")


if __name__ == "__main__":
    main()
