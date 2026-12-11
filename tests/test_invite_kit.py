"""The WhatsApp invite kit: brand, safety, the share link and the pictures."""
from __future__ import annotations

import re
from urllib.parse import parse_qs, unquote, urlsplit

import pytest

from doorway.page import visible_text
from gtm.config import brand, settings
from gtm.guard import lint_text
from invite_kit.page import card_list, copy, invite_link, message_with_link, render, whatsapp_url
from invite_kit.render import SCENES, clip_frames, sticker, write_card, write_moving_stickers, write_stickers

KIT = settings()["invite_kit"]
FILES = {"clip": "room-clip.gif", "clip_video": "room-clip.mp4",
         **{f"sticker-{k}": f"sticker-{k}.webp" for k in copy()["stickers"]},
         **{f"sticker-{k}-png": f"sticker-{k}.png" for k in copy()["stickers"]},
         **{f"moving-{k}": f"moving-{k}.webp" for k in copy()["moving"]},
         **{f"moving-{k}-gif": f"moving-{k}.gif" for k in copy()["moving"]},
         **{f"card-{c['key']}-{size}": f"card-{c['key']}-{size}.png" for c in copy()["cards"] for size in ("square", "story")},
         **{f"hook-{a['key']}": f"hook-{a['key']}.png" for a in copy()["activities"]},
         **{f"feel-{k}": f"feel-{k}.webp" for k in copy()["feelings"]},
         **{f"note-{n['key']}": f"note-{n['key']}.png" for n in copy()["notes"]},
         **{f"feel-{k}-png": f"feel-{k}.png" for k in copy()["feelings"]},
         **{f"feelmove-{k}": f"feelmove-{k}.webp" for k in copy()["feelings_moving"]},
         **{f"feelmove-{k}-gif": f"feelmove-{k}.gif" for k in copy()["feelings_moving"]},
         **{f"hook-{a['key']}-gif": f"hook-{a['key']}.gif" for a in copy()["activities"]}}
CARD_TEXT = [c[field] for c in copy()["cards"] for field in ("share_text", "line", "label") if field in c]


def page(name: str | None = "Aanya", url: str | None = "https://soultied.app/join/demo-1") -> str:
    return render(name=name, invite_url=url, draft_id="kit-1", files=FILES)


@pytest.mark.parametrize("text", [m["text"] for m in copy()["messages"]]
                         + list(copy()["stickers"].values()) + list(copy()["moving"].values()) + CARD_TEXT
                         + list(copy()["feelings"].values()) + list(copy()["feelings_moving"].values())
                         + [n[f] for n in copy()["notes"] for f in ("label", "line")])
def test_every_message_and_caption_passes_the_brand_guard(text: str) -> None:
    assert lint_text(text) == []


def test_every_word_on_the_page_passes_the_brand_guard() -> None:
    assert lint_text(visible_text(page())) == []


def test_the_whatsapp_link_carries_the_message_and_the_tagged_invite() -> None:
    link = invite_link("https://soultied.app/join/demo-1", "kit-1")
    assert parse_qs(urlsplit(link).query)["src"] == [KIT["link_src"]]
    url = whatsapp_url(message_with_link("Come sit with me?", link))
    assert url.startswith(KIT["share_base"] + "?text=")
    assert unquote(url.split("?text=", 1)[1]) == f"Come sit with me? {link}"


@pytest.mark.parametrize("bad", ["http://soultied.app/join/x", "https://evil.example/join", "javascript:alert(1)", None])
def test_a_link_off_soultied_falls_back_to_home(bad: str | None) -> None:
    assert invite_link(bad, "kit-1").startswith(settings()["links"]["base"])


def test_a_hostile_name_never_reaches_the_page() -> None:
    out = page(name="<script>alert(1)</script>")
    assert "<script>alert" not in out


def test_the_page_uses_only_brand_colours_and_fonts_and_loads_nothing_from_elsewhere() -> None:
    out = page()
    allowed = {v.lower() for v in brand()["palette"].values()}
    assert {c.lower() for c in re.findall(r"#[0-9a-fA-F]{6}\b", out)} <= allowed
    assert {f.strip() for f in re.findall(r"font-family:\s*([^;}]+)", out)} <= {"'Pixelify Sans'", "inherit", brand()["body_font"]}
    assert not re.search(r'src="https?://', out) and "<script src" not in out


def test_the_page_promises_soultied_never_messages_the_partner() -> None:
    assert copy()["page"]["trust"] in visible_text(page())


def test_the_clip_moves_and_loops() -> None:
    frames = clip_frames(0)
    assert len(frames) == KIT["clip_frames"]
    assert len({f.tobytes() for f in frames}) > 1, "the fire and lights must change between frames"
    assert frames[0].width % 2 == 0 and frames[0].height % 2 == 0, "an MP4 needs even sides"


@pytest.mark.parametrize("kind", list(copy()["stickers"]))
def test_stickers_are_whatsapp_sized_and_clear_around_the_edge(kind: str) -> None:
    image = sticker(kind, copy()["stickers"][kind], 0)
    assert image.size == (KIT["sticker_px"], KIT["sticker_px"]) and image.mode == "RGBA"
    assert image.getpixel((0, 0))[3] == 0


def test_sticker_files_fit_whatsapps_size_limit(tmp_path) -> None:
    for path in write_stickers(copy()["stickers"], 0, tmp_path):
        assert path.stat().st_size <= KIT["sticker_max_kb"] * 1024


@pytest.mark.parametrize("kind", list(copy()["moving"]))
def test_moving_stickers_move(kind: str) -> None:
    frames = [sticker(kind, copy()["moving"][kind], 0, f).tobytes() for f in (1, 2, 4)]   # enough frames to see it move
    assert len(set(frames)) > 1, f"{kind} must change between frames"


def test_moving_sticker_files_fit_whatsapps_size_limit(tmp_path) -> None:
    busiest = {k: copy()["moving"][k] for k in ("warm", "popcorn", "proud")}   # the most movement per frame
    for path in write_moving_stickers(busiest, 0, tmp_path):
        assert path.stat().st_size <= KIT["moving_max_kb"] * 1024
        assert path.with_suffix(".gif").exists()


def test_every_card_kind_has_a_scene_and_comes_in_chat_and_status_sizes(tmp_path) -> None:
    from PIL import Image
    for card in copy()["cards"]:
        if card["key"] == "room":
            continue                     # the room card comes from gtm/render/room_card.py
        assert card["key"] in SCENES
        square, story = write_card(card["key"], "Aanya", card, 0, tmp_path)
        assert Image.open(square).size == (KIT["card_px"], KIT["card_px"])
        assert Image.open(story).size == (KIT["card_px"], KIT["card_px"] * 16 // 9)


def test_each_card_has_its_own_tagged_link_so_the_team_can_compare_them() -> None:
    cards = card_list("kit-1", "https://soultied.app/join/demo-1")
    links = [c["link"] for c in cards]
    assert len(set(links)) == len(links)
    assert all(parse_qs(urlsplit(l).query)["src"] == [KIT["link_src"]] for l in links)


def test_every_card_on_the_page_has_a_send_button() -> None:
    assert page().count("data-card=") == len(copy()["cards"]) + len(copy()["notes"])


@pytest.mark.parametrize("kind", list(copy()["feelings"]))
def test_feelings_stickers_are_whatsapp_sized_and_clear_around_the_edge(kind: str) -> None:
    image = sticker(kind, copy()["feelings"][kind], 0)
    assert image.size == (KIT["sticker_px"], KIT["sticker_px"]) and image.getpixel((0, 0))[3] == 0


@pytest.mark.parametrize("kind", list(copy()["feelings_moving"]))
def test_moving_feelings_stickers_move(kind: str) -> None:
    frames = {sticker(kind, "x", 0, f).tobytes() for f in (1, 2, 4)}      # three frames are enough to see it move
    assert len(frames) > 1


def test_feelings_sticker_files_fit_whatsapps_size_limits(tmp_path) -> None:
    for path in write_stickers(copy()["feelings"], 0, tmp_path, "feel"):
        assert path.stat().st_size <= KIT["sticker_max_kb"] * 1024
    busiest = {k: copy()["feelings_moving"][k] for k in ("love", "excited", "miss")}   # the most movement per frame
    for path in write_moving_stickers(busiest, 0, tmp_path, "feelmove"):
        assert path.stat().st_size <= KIT["moving_max_kb"] * 1024


def test_sweet_notes_are_wide_cards_and_each_has_a_send_button() -> None:
    from invite_kit.render import note_card
    assert note_card(copy()["notes"][0], 0).size == tuple(KIT["note_px"])
    out = page()
    for n in copy()["notes"]:
        assert f'data-card="note-{n["key"]}.png"' in out
