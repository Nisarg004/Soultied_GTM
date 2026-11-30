"""Rebuild sim/demo_couples.json. All couples are fictional; times are chosen to trigger each rule."""
from __future__ import annotations

import json
from datetime import datetime, timedelta
from typing import Any

from gtm.config import ROOT

LIVE_START = "2026-11-21T00:00:00+00:00"
IST = "Asia/Kolkata"


def couple(place: str, shows: str, names: tuple[str, str], zones: tuple[tuple[str, str], tuple[str, str]],
           rows: list[tuple[str, str, int, dict[str, Any]]], email: bool = True, offers: bool = False,
           source: str = "reddit") -> dict[str, Any]:
    users = [f"usr_{place[4:]}_1", f"usr_{place[4:]}_2"]
    events = []
    for name, at, who, meta in rows:
        country, tz = zones[who]
        body = {"event": name, "at": at, "place_id": place, "user_id": users[who], "country": country,
                "timezone": tz, "source": source, "channel": "whatsapp",
                "consent": {"email": email, "push": False}, "meta": dict(meta)}
        if name == "place_created":
            body["meta"]["invite_url"] = f"https://soultied.app/join/demo-{place[4:]}"   # made up for the demo
        if offers:
            body["meta"]["consent_purposes"] = ["couple_updates", "offers"]
        events.append(body)
    profiles = [{"user_id": u, "name": n, "colourway": i} for i, (u, n) in enumerate(zip(users, names))]
    return {"place_id": place, "fictional": True, "shows": shows, "profiles": profiles, "events": events}


def letters(first: str, days: int, gap: int = 1) -> list[tuple[str, str, int, dict[str, Any]]]:
    start = datetime.fromisoformat(first)
    return [("letter_opened", (start + timedelta(days=d)).isoformat(), d % 2, {}) for d in range(0, days, gap)]


def main() -> None:
    india = (("IN", IST), ("IN", IST))
    split = (("IN", IST), ("CA", "America/Toronto"))
    c, s, j = "place_created", "invite_shared", "partner_joined"
    couples = [
        couple("plc_aanya_rohan", "The Seat path", ("Aanya", "Rohan"), india, [
            (c, "2026-11-21T10:00:00+05:30", 0, {}), (s, "2026-11-21T10:30:00+05:30", 0, {}),
            (j, "2026-11-22T09:30:00+05:30", 1, {}),
            ("movie_night", "2026-11-24T21:00:00+05:30", 0, {"service": "netflix"}),
            *letters("2026-11-25T20:00:00+05:30", 5)]),
        couple("plc_never_shared", "Leak 1a nudge", ("Meera", "Kabir"), india,
               [(c, "2026-11-21T14:00:00+05:30", 0, {})], source="search"),
        couple("plc_delhi_toronto", "Quiet-hours deferral across two zones", ("Ishaan", "Tara"), split, [
            (c, "2026-11-20T21:00:00+05:30", 0, {}), (s, "2026-11-20T21:20:00+05:30", 0, {}),
            (j, "2026-11-20T16:40:00-05:00", 1, {})], source="word_of_mouth"),
        couple("plc_no_consent", "In-app card, no email", ("Zoya", "Arjun"), india, [
            (c, "2026-11-21T10:30:00+05:30", 0, {}), (s, "2026-11-21T10:50:00+05:30", 0, {})], email=False),
        couple("plc_movie_limit", "Plus offer after a shared limit", ("Nina", "Leo"), india, [
            (c, "2026-11-07T18:00:00+05:30", 0, {}), (s, "2026-11-07T18:10:00+05:30", 0, {}),
            (j, "2026-11-08T20:00:00+05:30", 1, {}), *letters("2026-11-17T20:30:00+05:30", 6),
            ("movie_night", "2026-11-10T21:00:00+05:30", 0, {"service": "netflix"}),
            ("movie_night", "2026-11-14T21:00:00+05:30", 1, {"service": "netflix"}),
            ("movie_night", "2026-11-18T21:00:00+05:30", 0, {"service": "prime video"}),
            ("limit_reached", "2026-11-22T20:45:00+05:30", 1, {"limit": "movie_nights"})], offers=True),
        couple("plc_already_plus", "No upsell for a Plus couple", ("Dev", "Anika"), india, [
            (c, "2026-11-01T18:00:00+05:30", 0, {}), (s, "2026-11-01T18:10:00+05:30", 0, {}),
            (j, "2026-11-02T20:00:00+05:30", 1, {}), *letters("2026-11-17T19:30:00+05:30", 6),
            ("plus_started", "2026-11-18T20:00:00+05:30", 0,
             {"plan": "yearly", "expires_at": "2027-11-18T20:00:00+05:30"}),
            ("limit_reached", "2026-11-22T20:15:00+05:30", 0, {"limit": "games"})], offers=True),
        couple("plc_quiet", "One gentle win-back", ("Sara", "Vikram"), india, [
            (c, "2026-11-03T18:00:00+05:30", 0, {}), (s, "2026-11-03T18:10:00+05:30", 0, {}),
            (j, "2026-11-04T20:00:00+05:30", 1, {}), *letters("2026-11-05T20:00:00+05:30", 4),
            ("movie_night", "2026-11-15T20:00:00+05:30", 0, {"service": "jiohotstar"}),
            ("went_quiet", "2026-11-22T20:00:00+05:30", 0, {})], offers=True),
        couple("plc_in_renewal", "India Plus code ends in 5 days", ("Riya", "Neel"), india, [
            (c, "2026-10-20T18:00:00+05:30", 0, {}), (s, "2026-10-20T18:10:00+05:30", 0, {}),
            (j, "2026-10-21T20:00:00+05:30", 1, {}), *letters("2026-10-22T20:00:00+05:30", 40, 2),
            ("plus_started", "2026-10-29T11:00:00+05:30", 0,
             {"plan": "monthly", "expires_at": "2026-11-28T11:00:00+05:30"})]),
        couple("plc_holdout", "Held out: logged, nothing sent", ("Omar", "Lina"), india, [
            (c, "2026-11-21T11:30:00+05:30", 0, {}), (s, "2026-11-21T11:45:00+05:30", 0, {})],
            source="instagram"),
    ]
    data = {"note": "Every couple here is fictional. Aanya and Rohan are Soultied's made-up demo couple.",
            "live_start": LIVE_START, "couples": couples}
    path = ROOT / "sim" / "demo_couples.json"
    path.write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Wrote {len(couples)} fictional couples to {path}")


if __name__ == "__main__":
    main()
