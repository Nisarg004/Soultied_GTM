"""The partner's doorway: brand, safety, time zones and the share card."""
from __future__ import annotations

import re
from datetime import datetime, timezone

import pytest
from PIL import Image

from doorway.build import DEMO_NOW, build_all
from doorway.page import copy, proposed_night, render, variant_link, visible_text
from doorway.share_card import render_share_card
from gtm.config import brand, settings
from gtm.guard import lint_text

NIGHT = proposed_night(DEMO_NOW, "Asia/Kolkata")
VARIANTS = settings()["doorway"]["variants"]


def page(variant: str = "C", name: str | None = "Aanya", url: str | None = "https://soultied.app/join/demo-1") -> str:
    return render(variant, name=name, colourway=0, invite_url=url, night=NIGHT, draft_id="d1")


def test_variant_a_is_the_sign_in_wall_as_observed_today() -> None:
    text = visible_text(page("A"))
    for line in ("Sign in to take your seat.", "Continue with Google",
                 "Your seat is saved to your Google account, so you can come back from any phone or laptop.",
                 "We only use your Google account to sign you in. Your letters stay between the two of you."):
        assert line in text
    assert "Aanya" not in text, "the control must not name the inviter, because today's page doesn't"
    assert 'id="plan"' not in page("A") and "og:image" not in page("A")


@pytest.mark.parametrize("variant", ["B", "C"])
def test_proposals_name_the_inviter_and_offer_a_night(variant: str) -> None:
    out = page(variant)
    assert "Aanya saved you a seat." in visible_text(out)
    assert 'id="plan"' in out and 'data-night="2026-12-04T21:00:00+05:30"' in out
    assert "Friday 4 December, 9:00 pm IST" in visible_text(out)


def test_c_adds_the_first_night_steps_and_a_peek_link_and_b_does_not() -> None:
    assert "How your first night goes" in visible_text(page("C"))
    assert "Peek at a demo room first" in visible_text(page("C"))
    assert "How your first night goes" not in visible_text(page("B"))
    assert "Peek at a demo room" not in visible_text(page("B"))


@pytest.mark.parametrize("variant", VARIANTS)
def test_every_word_passes_the_brand_guard(variant: str) -> None:
    assert lint_text(visible_text(page(variant))) == []


@pytest.mark.parametrize("variant", VARIANTS)
def test_only_palette_colours_and_only_brand_fonts(variant: str) -> None:
    out = page(variant)
    allowed = {v.lower() for v in brand()["palette"].values()}
    assert {c.lower() for c in re.findall(r"#[0-9a-fA-F]{6}\b", out)} <= allowed
    assert {f.strip() for f in re.findall(r"font-family:\s*([^;}]+)", out)} <= {"'Pixelify Sans'", "inherit", brand()["body_font"]}
    assert "border-radius: 0" in out


@pytest.mark.parametrize("variant", VARIANTS)
def test_page_is_self_contained_with_no_trackers(variant: str) -> None:
    out = page(variant)
    assert not re.findall(r"<(?:link|iframe|embed)\b|<script[^>]+src=|@import|url\(\s*['\"]?https?:", out)
    assert not re.findall(r"""<img[^>]+src=["']https?:""", out)
    assert "fetch(" not in out and "XMLHttpRequest" not in out and "sendBeacon" not in out


@pytest.mark.parametrize("hostile", ["<script>alert(1)</script>", "Aanya\"><img src=x onerror=alert(1)>", "😀😀", None, "  "])
def test_a_hostile_or_missing_name_cannot_inject_anything(hostile: str | None) -> None:
    out = page("C", name=hostile)
    assert "<script>alert" not in out and "onerror" not in out
    assert copy()["fallback_name"] + " saved you a seat." in visible_text(out)


def test_the_join_button_only_ever_points_at_soultied_and_carries_the_variant() -> None:
    good = variant_link("https://soultied.app/join/demo-1", "B", "d1")
    assert good.startswith("https://soultied.app/join/demo-1?") and "v=B" in good and "d=d1" in good
    for bad in ("https://evil.example/join", "http://soultied.app/join", "javascript:alert(1)", None, "https://soultied.app/a b"):
        link = variant_link(bad, "B", "d1")
        assert link.startswith("https://soultied.app/?"), bad
    assert 'href="https://evil.example' not in page("C", url="https://evil.example/join")


def test_the_page_never_collects_or_asks_for_personal_data() -> None:
    out = page("C")
    assert "<form" not in out and "<input" not in out and "mailto:" not in out and "tel:" not in out


def test_the_phone_note_and_the_late_night_hint_start_hidden_and_the_script_decides() -> None:
    out = page("C")
    assert 'id="device" hidden' in out and 'id="hint" hidden' in out
    assert "matchMedia" in out and "Intl.DateTimeFormat" in out
    assert "laptop or desktop" in visible_text(out)


def test_the_night_is_the_next_friday_at_least_a_day_away_in_the_inviters_own_time() -> None:
    assert NIGHT.isoformat() == "2026-12-04T21:00:00+05:30"
    thursday_late = datetime(2026, 12, 3, 16, 30, tzinfo=timezone.utc)   # 22:00 in Delhi, 23 h before Friday 9 pm
    assert proposed_night(thursday_late, "Asia/Kolkata").isoformat() == "2026-12-11T21:00:00+05:30"
    toronto = proposed_night(DEMO_NOW, "America/Toronto")
    assert (toronto.hour, toronto.weekday(), toronto.utcoffset().total_seconds()) == (21, 4, -5 * 3600)


def test_unknown_variant_is_an_error() -> None:
    with pytest.raises(ValueError):
        page("Z")


@pytest.mark.parametrize("variant", ["B", "C"])
def test_link_preview_tags_follow_whatsapps_rules(variant: str) -> None:
    out = page(variant)
    assert '<meta property="og:title" content="Aanya saved you a seat.">' in out
    image = re.search(r'og:image" content="([^"]+)"', out).group(1)
    assert image.startswith("https://") and image.endswith("d1.png"), "WhatsApp needs an absolute image URL"
    assert 'og:image:width" content="1200"' in out and 'og:image:height" content="630"' in out
    assert "og:image" not in page("A"), "the control keeps today's plain preview"


def test_share_card_is_small_enough_and_the_right_shape(tmp_path) -> None:
    path = render_share_card("Aanya", 0, tmp_path, "card")
    assert path.stat().st_size <= settings()["doorway"]["og_max_bytes"]
    with Image.open(path) as card:
        assert card.size == (1200, 630) and card.width / card.height <= 4
    assert render_share_card("😀", 2, tmp_path, "other").exists(), "an undrawable name falls back instead of printing boxes"


def test_build_all_writes_three_pages_and_a_card_per_demo_couple(tmp_path) -> None:
    written = {p.name for p in build_all(DEMO_NOW)}
    assert {"A.html", "B.html", "C.html", "card.png"} <= written
