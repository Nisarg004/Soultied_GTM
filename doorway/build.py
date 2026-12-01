"""Build the doorway pages and share cards for the fictional demo couples.

    python -m doorway.build            # writes out/doorways/<place>/A.html, B.html, C.html and card.png
"""
from __future__ import annotations

import json
from datetime import datetime, timezone

from doorway.page import proposed_night, render
from doorway.share_card import render_share_card
from gtm import config
from gtm.config import ROOT, settings

# A fixed moment, so the demo pages and their tests don't change from day to day.
DEMO_NOW = datetime(2026, 12, 2, 6, 0, tzinfo=timezone.utc)
ZONES = {"plc_aanya_rohan": "Asia/Kolkata", "plc_delhi_toronto": "Asia/Kolkata"}


def demo_couples() -> list[dict]:
    data = json.loads((ROOT / "sim" / "demo_couples.json").read_text(encoding="utf-8"))
    return [c for c in data["couples"] if c["place_id"] in ZONES]


def build_all(now: datetime = DEMO_NOW) -> list:
    written = []
    for couple in demo_couples():
        place = couple["place_id"]
        inviter = couple["profiles"][0]
        folder = config.OUT / "doorways" / place
        night = proposed_night(now, ZONES[place])
        for variant in settings()["doorway"]["variants"]:
            page = render(variant, name=inviter["name"], colourway=inviter["colourway"],
                          invite_url=f"https://soultied.app/join/demo-{place.removeprefix('plc_')}",
                          night=night, draft_id=f"doorway-{place}")
            path = folder / f"{variant}.html"
            folder.mkdir(parents=True, exist_ok=True)
            path.write_text(page, encoding="utf-8")
            written.append(path)
        written.append(render_share_card(inviter["name"], inviter["colourway"], folder, "card"))
    return written


def main() -> None:
    for path in build_all():
        print(path)


if __name__ == "__main__":
    main()
