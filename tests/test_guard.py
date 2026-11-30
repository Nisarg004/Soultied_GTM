import json

import pytest

from gtm.config import brand, settings
from gtm.factory import Copy, Factory, Person, build_prompt, fill, retire_variant, specs
from gtm.guard import judge, lint_copy, lint_public, lint_text
from gtm.llm.base import LLMError, LLMResult
from gtm.llm.mock import MockProvider
from gtm.render.room_card import SIZES, render_card
from tests.conftest import T0

BAD = [
    ("Unlock premium engagement features now!!", "banned_phrase"),
    ("Revolutionise your relationship!", "banned_phrase"),
    ("You have unlocked a new room.", "banned_phrase"),
    ("Spend your stitches tonight.", "unexplained_term:stitches"),
    ("Try After dark tonight.", "unexplained_term:after_dark"),
    ("Keep the fire going.", "unexplained_term:fire"),
    ("Your place is ready.", "unexplained_term:place"),
    ("Get Plus today.", "unexplained_term:plus"),
    ("Click the Netflix logo to start.", "logo_reference"),
    ("Movie night tonight!!", "hype"),
    ("This is AMAZING news.", "hype"),
    ("You forgot about them.", "guilt"),
    ("Send nudes.", "explicit"),
    ("10,000 couples love Soultied.", "unverifiable_claim"),
    ("Proven to bring couples closer.", "unverifiable_claim"),
    ("Aanya and Rohan are a real couple.", "unlabelled_fictional"),
]
GOOD = [
    "Make it feel like the same room.", "Rohan is missing you.", "One of you pays, you both get it.",
    "Stitches are Soultied's currency for decorating your room.",
    "The fire grows with the days you both showed up.",
    "Plus means as many movie nights as you like.",
    "Watch together on HBO Max, Sony LIV or ZEE5. Pay with UPI.",
    "The first place we visited was Essex.",
]


@pytest.mark.parametrize("text,code", BAD)
def test_known_bad_text_is_caught(text, code):
    assert code in lint_text(text)


@pytest.mark.parametrize("text", GOOD)
def test_known_good_text_passes(text):
    assert lint_text(text) == []


def copy(**changes):
    return Copy(**{"subject": "Hello", "body": "Come and sit down.", "share_text": "", "card": "Come in.", **changes})


def test_length_limits():
    assert "email_too_long" in lint_copy(copy(body="word " * 91), "W1")
    assert "share_text_too_long" in lint_copy(copy(share_text="{link}" + "x" * 281), "S1")
    assert "card_too_long" in lint_copy(copy(card="x" * 241), "W1")


def test_slots_are_checked():
    assert "unknown_slot:email" in lint_copy(copy(body="Hi {email}"), "W1")
    assert "missing_slot:link" in lint_copy(copy(share_text="Come over"), "S1")
    assert "missing_share_text" in lint_copy(copy(), "S1")


def test_prices_must_come_from_slots_and_match_the_country():
    assert "typed_price" in lint_copy(copy(body="Only $3.99 a month"), "K1")
    assert "wrong_currency" in lint_text("It costs ₹149 a month.", country="US")
    assert "wrong_currency" in lint_text("It costs $3.99 a month.", country="IN")
    assert lint_text("It costs ₹149 a month.", country="IN") == []
    assert "unknown_price" in lint_text("It costs ₹99 a month.", country="IN")


def test_public_content_needs_an_ai_label_and_a_fictional_label():
    assert "missing_ai_label" in lint_public("A cosy night in.", ai_label=False)
    assert "unlabelled_fictional" in lint_public("Aanya opens a letter.", ai_label=True)
    assert lint_public("Aanya and Rohan (fictional characters) open a letter.", ai_label=True) == []


def test_every_fallback_template_passes_the_lint_for_every_country():
    assert set(specs()) == set(settings()["consent"]["trigger_purpose"])
    for trigger, spec in specs().items():
        assert lint_copy(spec.fallback, trigger) == [], trigger
        for country in ("IN", "US"):
            message = fill(spec.fallback, trigger, Person(name="Aanya", country=country), FACTS, "https://soultied.app/?d=x")
            assert message.problems == [], (trigger, country, message.problems)


def test_every_mock_draft_passes_the_whole_guard(conn):
    for trigger in specs():
        variant = Factory(conn, MockProvider()).variant(trigger, "ROW", "reddit", "email", T0)
        assert not variant.provenance["fallback"], (trigger, variant.provenance)


FACTS = {"other": "Rohan", "limit": "movie_nights", "end_day": "Saturday 28 November", "last_moment": "letter",
         "letters": "3", "movies": "1", "fire_days": "14"}


class Recorder(MockProvider):
    def __init__(self):
        self.prompts = []

    def complete_json(self, role, prompt, schema, task=None):
        self.prompts.append(prompt)
        return super().complete_json(role, prompt, schema, task)


def test_variants_are_cached_so_cost_does_not_grow_with_users(conn):
    provider = Recorder()
    first = Factory(conn, provider).variant("S1", "IN", "reddit", "email", T0)
    calls = len(provider.prompts)
    again = Factory(conn, provider).variant("S1", "IN", "reddit", "email", T0)
    assert again.id == first.id and len(provider.prompts) == calls
    Factory(conn, provider).variant("S1", "ROW", "reddit", "email", T0)
    assert len(provider.prompts) > calls


def test_the_prompt_builder_cannot_receive_personal_data(conn):
    import inspect

    assert set(inspect.signature(build_prompt).parameters) == {
        "trigger", "country_group", "source", "channel", "problems", "feedback"}
    provider = Recorder()
    Factory(conn, provider).variant("K1", "IN", "reddit", "email", T0)
    text = "\n".join(provider.prompts)
    assert "usr_" not in text and "plc_" not in text and "@" not in text
    for line in brand()["voice"]["sounds_like"]:
        assert line in provider.prompts[0]


def test_a_bad_first_draft_is_rejected_then_regenerated(conn, monkeypatch):
    monkeypatch.setenv("CHAOS_BAD_DRAFT", "1")
    p = Factory(conn, MockProvider()).variant("S1", "IN", "reddit", "email", T0).provenance
    assert (p["regenerations"], p["fallback"]) == (1, False)
    assert "banned_phrase" in p["attempts"][0]["lint"]
    assert "Unlock premium" in json.dumps(p["attempts"][0])
    assert p["attempts"][1]["lint"] == [] and min(p["attempts"][1]["scores"].values()) >= 4


class AlwaysBad(MockProvider):
    calls = 0

    def complete_json(self, role, prompt, schema, task=None):
        self.calls += 1
        bad = {"subject": "Unlock it", "body": "Act now!!", "share_text": "{link}", "card": "Wow!!"}
        return LLMResult(data=bad, model="mock")


def test_falls_back_after_two_regenerations(conn):
    provider = AlwaysBad()
    v = Factory(conn, provider).variant("S1", "IN", "reddit", "email", T0)
    assert provider.calls == 3
    assert v.provenance["fallback"] and v.provenance["fallback_reason"] == "guard_failed"
    assert v.copy_ == specs()["S1"].fallback


class LowScore(MockProvider):
    def complete_json(self, role, prompt, schema, task=None):
        if role == "judge":
            return LLMResult(data={"warmth": 5, "clarity": 3, "fit": 5, "reason": "vague"}, model="mock")
        return super().complete_json(role, prompt, schema, task)


def test_one_judge_score_below_4_fails_the_draft(conn):
    v = Factory(conn, LowScore()).variant("S1", "IN", "reddit", "email", T0)
    assert v.provenance["fallback"] and v.provenance["attempts"][0]["scores"]["clarity"] == 3


class Malformed(MockProvider):
    def complete_json(self, role, prompt, schema, task=None):
        return LLMResult(data={"nope": 1}, model="mock")


def test_malformed_replies_fall_back_instead_of_crashing(conn):
    v = Factory(conn, Malformed()).variant("S1", "IN", "reddit", "email", T0)
    assert v.provenance["fallback"]
    with pytest.raises(LLMError):
        judge(Malformed(), copy(), "S1", "a moment")


def test_llm_down_uses_a_labelled_template_and_recovers_later(conn, monkeypatch):
    from gtm.llm.base import get_provider

    monkeypatch.setenv("LLM_DOWN", "1")
    v = Factory(conn, get_provider()).variant("S1", "IN", "reddit", "email", T0)
    assert (v.provenance["fallback"], v.provenance["fallback_reason"]) == (True, "llm_error")
    monkeypatch.delenv("LLM_DOWN")
    assert not Factory(conn, get_provider()).variant("S1", "IN", "reddit", "email", T0).provenance["fallback"]


def test_provenance_records_model_prompt_hash_and_guard_results(conn):
    p = Factory(conn, MockProvider()).variant("S1", "IN", "reddit", "email", T0).provenance
    assert {"provider", "model", "prompt_hash", "attempts", "regenerations", "fallback"} <= set(p)


def test_a_rejected_variant_is_not_reused_and_its_reason_reaches_the_writer(conn):
    provider = Recorder()
    first = Factory(conn, provider).variant("S1", "IN", "reddit", "email", T0)
    retire_variant(conn, first.id, "too_pushy")
    second = Factory(conn, provider).variant("S1", "IN", "reddit", "email", T0)
    assert second.id != first.id and second.copy_ != first.copy_
    assert "too_pushy" in "\n".join(provider.prompts)


def test_names_are_filled_locally_and_cleaned():
    template = specs()["W1"].fallback
    ok = fill(template, "W1", Person(name="Aanya", country="IN"), FACTS, "https://x")
    assert "Aanya" in ok.body and "{" not in ok.body
    for nasty in ("evil.com", "{link}", "A\nB", "x" * 60, "http://a", "😀😀"):
        text = fill(template, "W1", Person(name=nasty, country="IN"), FACTS, "https://x").body
        assert nasty not in text and "{" not in text


def test_seat_messages_never_name_the_partner():
    for trigger in ("S0", "S1", "S2", "S3"):
        message = fill(specs()[trigger].fallback, trigger, Person(name="Aanya", country="IN"), FACTS, "https://x")
        assert "Rohan" not in message.model_dump_json()


def test_plus_offer_has_the_limit_price_refund_and_shared_cover():
    for country, price in (("IN", "₹149"), ("US", "$3.99")):
        body = fill(specs()["K1"].fallback, "K1", Person(name="A", country=country), FACTS, "https://x").body
        assert price in body and "7 days" in body and "One of you pays, you both get it" in body
        assert "3 free movie nights" in body


def test_emails_say_how_to_stop_them():
    for trigger, spec in specs().items():
        assert "Stop" in fill(spec.fallback, trigger, Person(name="A", country="IN"), FACTS, "https://x").body


def test_room_cards_have_the_right_sizes_and_only_warm_colours(tmp_path):
    from PIL import Image

    paths = render_card("Aanya", 0, tmp_path, "demo")
    assert [Image.open(p).size for p in paths] == [SIZES["square"], SIZES["story"]] == [(1080, 1080), (1080, 1920)]
    colours = {c for _, c in Image.open(paths[0]).convert("RGB").getcolors(1_000_000)}
    for value in (brand()["palette"]["paper"], brand()["palette"]["ink"], brand()["palette"]["terracotta"]):
        assert tuple(int(value[i:i + 2], 16) for i in (1, 3, 5)) in colours


def test_all_eight_colourways_differ(tmp_path):
    assert len({render_card("A", i, tmp_path, f"c{i}")[0].read_bytes() for i in range(8)}) == 8


def test_card_text_never_uses_ligatures():
    from gtm.render.room_card import font

    face = font(60)
    assert face.getlength("fi") == pytest.approx(face.getlength("f") + face.getlength("i"), abs=2)


def test_names_the_font_cannot_draw_use_the_default(tmp_path):
    from gtm.render.room_card import drawable

    assert drawable("Sofia") and drawable("Zoë O'Neil")
    assert not drawable("आन्या") and not drawable("王")
    a = render_card("आन्या", 0, tmp_path, "a")[0].read_bytes()
    assert a == render_card(None, 0, tmp_path, "b")[0].read_bytes()
