"""The Studio's copy follows the brand rules, and its page runs offline from the files the build writes."""
from __future__ import annotations

import re
from pathlib import Path

import pytest

from gtm.guard import lint_text
from invite_kit.page import copy

STUDIO = copy()["studio"]
PAGE = Path(__file__).resolve().parents[1] / "prototype"


def _texts() -> list[str]:
    out = [v for v in STUDIO.values() if isinstance(v, str)] + list(STUDIO["chips"])
    for mood in STUDIO["moods"].values():
        out += [mood[k] for k in ("caption", "label", "sweet", "flirty", "short")]
    for place in STUDIO["places"].values():
        out += [place["phrase"], place["label"]]
    return out


@pytest.mark.parametrize("text", _texts())
def test_studio_copy_passes_the_brand_guard(text: str) -> None:
    assert lint_text(text.replace("{place}", "Goa")) == []


@pytest.mark.parametrize("mood", list(STUDIO["moods"]))
def test_every_mood_has_three_messages_with_only_a_place_slot(mood: str) -> None:
    for kind in ("sweet", "flirty", "short"):
        assert set(re.findall(r"{(\w+)}", STUDIO["moods"][mood][kind])) <= {"place"}
    assert STUDIO["moods"][mood]["words"]


def test_defaults_and_places_exist() -> None:
    assert STUDIO["default_mood"] in STUDIO["moods"] and STUDIO["default_place"] in STUDIO["places"]
    assert all(p["words"] for p in STUDIO["places"].values())


def test_the_studio_page_loads_only_local_files() -> None:
    html = (PAGE / "studio.html").read_text(encoding="utf-8")
    assert "generated/data.js" in html and "studio.js" in html
    assert not re.search(r'(src|href)="https?://', html)
    js = (PAGE / "studio.js").read_text(encoding="utf-8")
    assert "fetch(" not in js and "XMLHttpRequest" not in js        # a photo or prompt never leaves the device
