"""Build the WhatsApp invite kit for the fictional demo couples.

    python -m invite_kit.build      # writes out/invite_kit/<place>/: index.html, the clip, stickers and cards
"""
from __future__ import annotations

import shutil
from pathlib import Path

from doorway.build import ZONES, demo_couples
from gtm import config
from gtm.render.room_card import render_card
from invite_kit.activation import write_hooks, write_pages
from invite_kit.page import copy, inviter_name, render
from invite_kit.render import write_card, write_clip, write_moving_stickers, write_notes, write_stickers


def build_kit(couple: dict, folder: Path) -> Path:
    place = couple["place_id"]
    inviter = couple["profiles"][0]
    name, look = inviter_name(inviter["name"]), inviter["colourway"]
    words = copy()
    shutil.rmtree(folder, ignore_errors=True)      # generated output: start clean each time
    folder.mkdir(parents=True, exist_ok=True)
    clip = write_clip(look, folder)
    files = {"clip": clip["gif"].name}
    if "mp4" in clip:
        files["clip_video"] = clip["mp4"].name
    for path in write_stickers(words["stickers"], look, folder):
        kind = path.stem.removeprefix("sticker-")
        files[f"sticker-{kind}"], files[f"sticker-{kind}-png"] = path.name, path.with_suffix(".png").name
    for path in write_moving_stickers(words["moving"], look, folder):
        kind = path.stem.removeprefix("moving-")
        files[f"moving-{kind}"], files[f"moving-{kind}-gif"] = path.name, path.with_suffix(".gif").name
    for path in write_stickers(words["feelings"], look, folder, "feel"):            # feelings, still
        kind = path.stem.removeprefix("feel-")
        files[f"feel-{kind}"], files[f"feel-{kind}-png"] = path.name, path.with_suffix(".png").name
    for path in write_moving_stickers(words["feelings_moving"], look, folder, "feelmove"):   # feelings, moving
        kind = path.stem.removeprefix("feelmove-")
        files[f"feelmove-{kind}"], files[f"feelmove-{kind}-gif"] = path.name, path.with_suffix(".gif").name
    for path in write_notes(words["notes"], look, folder):                         # sweet notes
        files[path.stem] = path.name
    for path in render_card(name, look, folder, "card-room"):      # the room card: square and story
        files[path.stem] = path.name
    for card in words["cards"]:
        if card["key"] != "room":
            for path in write_card(card["key"], name, card, look, folder):
                files[path.stem] = path.name
    invite_url, draft_id = f"https://soultied.app/join/demo-{place.removeprefix('plc_')}", f"kit-{place}"
    for key, still in write_hooks(look, folder).items():         # activation: a hook sticker per moment
        files[f"hook-{key}"], files[f"hook-{key}-gif"] = still.name, still.with_suffix(".gif").name
    write_pages(name=inviter["name"], invite_url=invite_url, draft_id=draft_id, colourway=look, folder=folder)
    page = render(name=inviter["name"], invite_url=invite_url, draft_id=draft_id, files=files)
    path = folder / "index.html"
    path.write_text(page, encoding="utf-8")
    return path


def build_all() -> list[Path]:
    return [build_kit(c, config.OUT / "invite_kit" / c["place_id"]) for c in demo_couples() if c["place_id"] in ZONES]


def main() -> None:
    for path in build_all():
        print(path)


if __name__ == "__main__":
    main()
