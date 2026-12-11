"""Activation: sharing one moment to WhatsApp, Snapchat or Instagram, with a hook sticker and its own page."""
from __future__ import annotations

import io
import re
from urllib.parse import parse_qs, urlsplit

import pytest

from doorway.page import visible_text
from gtm.config import brand, settings
from gtm.guard import lint_text
from invite_kit.activation import (activities, activity_link, channels, hook_sticker, page_link, render_page,
                                   share_rows)
from invite_kit.page import copy

ACT = settings()["activation"]
URL = "https://soultied.app/join/demo-1"
KEYS = [a["key"] for a in activities()]
FILES = {**{f"hook-{k}": f"hook-{k}.gif" for k in KEYS}, **{f"activity-{k}": f"activity-{k}.html" for k in KEYS}}


def page(key: str = "movie", name: str | None = "Aanya", url: str | None = URL) -> str:
    return render_page(key, name=name, invite_url=url, draft_id="kit-1", colourway=0, files=FILES)


def _words(item: dict) -> list[str]:
    out = [item["label"], item["hook"], item["note"]]
    for value in item["page"].values():
        out += [v.format(inviter="Aanya") for v in (value if isinstance(value, list) else [value])]
    return out


@pytest.mark.parametrize("text", [w for a in activities() for w in _words(a)]
                         + [v for k, v in copy()["activation"].items() if isinstance(v, str)]
                         + [x for c in copy()["activation"]["channels"].values() for x in c.values()])
def test_every_activation_word_passes_the_brand_guard(text: str) -> None:
    assert lint_text(text) == []


@pytest.mark.parametrize("key", KEYS)
def test_every_word_on_each_moment_page_passes_the_brand_guard(key: str) -> None:
    assert lint_text(visible_text(page(key))) == []


def test_each_moment_on_each_app_has_its_own_link_on_soultied() -> None:
    links = [activity_link(URL, k, ch, "kit-1") for k in KEYS for ch in channels()]
    assert len(set(links)) == len(KEYS) * len(channels())
    for k in KEYS:
        for ch, src in channels().items():
            parts = urlsplit(activity_link(URL, k, ch, "kit-1"))
            query = parse_qs(parts.query)
            assert parts.netloc == settings()["links"]["host"] and parts.scheme == "https"
            assert query[ACT["link_param"]] == [k] and query["src"] == [src] and query["d"] == [f"kit-1-{k}-{ch}"]


@pytest.mark.parametrize("bad", ["https://evil.example/x", "javascript:alert(1)", None])
def test_a_link_off_soultied_falls_back_to_home(bad: str | None) -> None:
    assert activity_link(bad, "movie", "instagram", "kit-1").startswith(settings()["links"]["base"])
    assert page_link(bad, "movie", "kit-1").startswith(settings()["links"]["base"])


def test_unknown_moments_and_apps_fail_loudly() -> None:
    with pytest.raises(ValueError):
        activity_link(URL, "nope", "whatsapp", "kit-1")
    with pytest.raises(ValueError):
        activity_link(URL, "movie", "fax", "kit-1")


def test_share_rows_cover_every_moment_and_app() -> None:
    rows = share_rows(URL, "kit-1")
    assert [r["key"] for r in rows] == KEYS and all(set(r["links"]) == set(channels()) for r in rows)


@pytest.mark.parametrize("key", KEYS)
def test_hook_stickers_are_sticker_sized_clear_at_the_corner_and_small(key: str) -> None:
    item = next(a for a in activities() if a["key"] == key)
    image = hook_sticker(item["art"], item["hook"], 0)
    assert image.size == (ACT["hook_px"], ACT["hook_px"])
    assert image.getpixel((0, 0))[3] == 0
    buffer = io.BytesIO()
    image.save(buffer, "WEBP", quality=80, method=2)
    assert buffer.tell() <= settings()["invite_kit"]["sticker_max_kb"] * 1024


def test_the_moving_hook_actually_moves() -> None:
    item = activities()[1]
    frames = [hook_sticker(item["art"], item["hook"], 0, f).tobytes() for f in range(1, ACT["hook_frames"] + 1)]
    assert len(set(frames)) > 1


def test_a_hostile_name_never_reaches_a_moment_page() -> None:
    assert "<script>alert" not in page(name="<script>alert(1)</script>")


@pytest.mark.parametrize("key", KEYS)
def test_moment_pages_use_only_brand_colours_and_fonts_and_load_nothing_from_elsewhere(key: str) -> None:
    out = page(key)
    allowed = {v.lower() for v in brand()["palette"].values()}
    assert {c.lower() for c in re.findall(r"#[0-9a-fA-F]{6}\b", out)} <= allowed
    assert {f.strip() for f in re.findall(r"font-family:\s*([^;}]+)", out)} <= {"'Pixelify Sans'", "inherit", brand()["body_font"]}
    assert not re.search(r'src="https?://', out) and "<script src" not in out


def test_each_moment_page_links_to_the_other_moments_and_has_one_button() -> None:
    out = page("movie")
    assert out.count('id="join"') == 1
    for k in KEYS:
        assert (f'href="activity-{k}.html"' in out) == (k != "movie")
