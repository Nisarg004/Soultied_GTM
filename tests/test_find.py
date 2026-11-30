import json
from datetime import date, timedelta

import httpx
import pytest

from find.allocator import allocate
from find.calendar import plan_calendar
from find.gaps import find_gaps, load_queries
from find.reply import DISCLOSURE
from find.score import risk_flags, scrub
from find.service import (
    add_posts, calendar_drafts, fixture_posts, gap_briefs, hidden_counts, mark, purge, ready_posts,
)
from find.sources.bluesky import search
from find.sources.clipper import clip
from find.sources.post import Post
from gtm.config import settings
from gtm.guard import lint_public, lint_text
from gtm.llm.mock import MockProvider
from tests.conftest import T0


@pytest.fixture
def loaded(conn):
    add_posts(conn, MockProvider(), fixture_posts(), T0)
    return conn


@pytest.mark.parametrize("raw,gone", [
    ("ask @jane.doe about it", "jane"), ("thanks u/some_user", "some_user"), ("mail me a.b@c.com", "a.b@c.com"),
    ("see https://x.com/me/1", "x.com"), ("call +91 98765 43210", "98765"), ("my boyfriend Raj moved", "Raj"),
    ("hi, my name is Priya", "Priya"),
])
def test_personal_details_are_removed_before_storing_or_scoring(raw, gone):
    assert gone not in scrub(raw)


class Spy(MockProvider):
    def __init__(self):
        self.prompts = []

    def complete_json(self, role, prompt, schema, task=None):
        self.prompts.append(prompt)
        return super().complete_json(role, prompt, schema, task)


def test_no_author_or_handle_reaches_the_database_or_a_prompt(conn):
    spy = Spy()
    post = clip("https://example.com/thread/1?utm_source=me#x", "@jane how can we watch Netflix together?", True)
    add_posts(conn, spy, [post], T0)
    assert "jane" not in "\n".join(conn.iterdump()) + "\n".join(spy.prompts)
    assert conn.execute("SELECT url FROM find_posts").fetchone()["url"] == "https://example.com/thread/1"


@pytest.mark.parametrize("text,flag", [
    ("I'm 16 and my boyfriend moved away", "possible_minor"), ("(17F) how do we call", "possible_minor"),
    ("I don't want to live anymore", "distress"), ("he checks my phone and I'm scared of him", "abuse"),
    ("we broke up last night", "breakup"),
])
def test_risk_rules_work_even_if_the_llm_misses_them(text, flag):
    assert flag in risk_flags(text, promo_allowed=True)


def test_adults_are_not_flagged_as_minors():
    assert risk_flags("I'm 24 and he is 25, 16 hours apart by plane", promo_allowed=True) == set()


def test_risky_posts_never_get_a_reply_or_appear(loaded):
    shown = ready_posts(loaded)
    assert len(fixture_posts()) >= 30 and len(shown) >= 6
    assert all(not p.score.risk_flags for p in shown)
    assert sum(hidden_counts(loaded).values()) >= 5
    risky = {r["id"] for r in loaded.execute("SELECT id, score FROM find_posts") if json.loads(r["score"])["risk_flags"]}
    drafted = {r["post_id"] for r in loaded.execute("SELECT post_id FROM find_drafts WHERE kind = 'reply'")}
    assert risky and not risky & drafted


def test_sensitive_post_text_is_not_kept(loaded):
    for row in loaded.execute("SELECT text, score FROM find_posts"):
        if {"distress", "abuse", "possible_minor"} & set(json.loads(row["score"])["risk_flags"]):
            assert row["text"] == ""


def test_promotion_needs_the_founder_to_confirm_the_space_allows_it(conn):
    text = "How can my girlfriend and I watch Netflix together long distance?"
    add_posts(conn, MockProvider(), [clip("https://reddit.com/r/x/1", text, False)], T0)
    assert ready_posts(conn) == [] and hidden_counts(conn) == {"self_promo_banned_space": 1}


def test_replies_help_first_and_disclose_whenever_they_mention_soultied(loaded):
    replies = [p.reply for p in ready_posts(loaded) if p.reply]
    assert any("Soultied" in r for r in replies) and any("Soultied" not in r for r in replies)
    for r in replies:
        assert lint_text(r) == []
        if "Soultied" in r:
            assert DISCLOSURE in r and "src=" in r and "&d=" in r
            assert not r.startswith("Soultied") and r.index("Soultied") > 60
        else:
            assert "soultied.app" not in r


class Pushy(MockProvider):
    def complete_json(self, role, prompt, schema, task=None):
        from gtm.llm.base import LLMResult

        if (task or {}).get("kind") == "reply":
            data = {"answer": "Unlock it now!! https://evil.example", "mention": True, "mention_text": "Best app!!"}
            return LLMResult(data=data, model="x")
        return super().complete_json(role, prompt, schema, task)


def test_a_bad_reply_falls_back_to_the_template(conn):
    add_posts(conn, Pushy(), fixture_posts(), T0)
    text = " ".join(p.reply for p in ready_posts(conn) if p.reply)
    assert "Unlock" not in text and "evil.example" not in text


def test_find_works_when_the_llm_is_down(conn, monkeypatch):
    from gtm.llm.base import get_provider

    monkeypatch.setenv("LLM_DOWN", "1")
    add_posts(conn, get_provider(), fixture_posts(), T0)
    assert all(not p.score.risk_flags for p in ready_posts(conn))
    assert len(calendar_drafts(conn, get_provider(), date(2026, 12, 1), T0)) == 9


def test_nothing_is_ever_posted_by_the_machine():
    from pathlib import Path

    for path in (Path(__file__).parents[1] / "find").rglob("*.py"):
        source = path.read_text()
        for forbidden in ("createRecord", "uploadBlob", "oauth.reddit.com", "praw", "submit_post"):
            assert forbidden not in source


def test_posts_are_deleted_after_30_days(loaded):
    assert purge(loaded, T0 + timedelta(days=29)) == 0
    assert purge(loaded, T0 + timedelta(days=31)) == len(fixture_posts())
    assert loaded.execute("SELECT COUNT(*) FROM find_drafts WHERE kind = 'reply'").fetchone()[0] == 0


def test_the_same_post_is_only_handled_once(loaded):
    before = loaded.execute("SELECT COUNT(*) FROM find_drafts").fetchone()[0]
    assert add_posts(loaded, MockProvider(), fixture_posts(), T0) == 0
    assert loaded.execute("SELECT COUNT(*) FROM find_drafts").fetchone()[0] == before


def test_founder_marks_what_they_posted_by_hand(loaded):
    draft = next(p.draft_id for p in ready_posts(loaded) if p.reply)
    mark(loaded, draft, "posted_by_hand")
    assert draft not in {p.draft_id for p in ready_posts(loaded)}
    with pytest.raises(ValueError):
        mark(loaded, draft, "auto_posted")


@pytest.mark.parametrize("url", ["javascript:alert(1)", "http://x", "not a url", ""])
def test_clipper_needs_a_real_https_link(url):
    with pytest.raises(ValueError):
        clip(url, "hello", True)


def test_bluesky_search_reads_posts_and_drops_authors():
    seen = []

    def handler(request):
        seen.append(request)
        if "createSession" in str(request.url):
            return httpx.Response(200, json={"accessJwt": "jwt"})
        return httpx.Response(200, json={"posts": [
            {"uri": "at://did:plc:abc/app.bsky.feed.post/3k", "author": {"handle": "jane.bsky.social"},
             "record": {"text": "how do we watch together?"}},
            {"uri": "broken", "record": {}}]})

    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        posts = search(["watch together"], client, handle="me", app_password="pw")
    assert posts == [Post(source="bluesky", url="https://bsky.app/profile/did:plc:abc/post/3k",
                          text="how do we watch together?", promo_allowed=True)]
    assert seen[-1].headers["Authorization"] == "Bearer jwt"


def test_bluesky_errors_give_no_posts_instead_of_crashing():
    with httpx.Client(transport=httpx.MockTransport(lambda r: httpx.Response(429))) as client:
        assert search(["x"], client) == []


def test_calendar_has_three_labelled_posts_a_week_for_three_weeks(conn):
    start = date(2026, 12, 1)
    slots = plan_calendar(start)
    assert len(slots) == 9 and len({s.content_id for s in slots}) == 9
    assert all(start < s.day <= start + timedelta(days=28) for s in slots)
    assert {s.format for s in slots} == {"carousel", "reel", "caption"}
    drafts = calendar_drafts(conn, MockProvider(), start, T0)
    assert len(drafts) == 9
    for d in drafts:
        assert lint_public(d.full_text(), ai_label=d.ai_label) == []
        assert "Aanya" in d.full_text() and "fictional" in d.full_text()
    assert len(calendar_drafts(conn, MockProvider(), start, T0)) == 9   # reused, not rewritten
    assert conn.execute("SELECT COUNT(*) FROM find_drafts WHERE kind = 'post'").fetchone()[0] == 9


def test_gap_finder_leaves_out_pages_that_already_exist(conn):
    gaps = find_gaps(load_queries())
    assert len(gaps) == settings()["find"]["gap_briefs"]
    assert all(g.modifier for g in gaps)
    assert any(g.service == "jiohotstar" and g.modifier == "from_abroad" for g in gaps)
    assert [g.missed for g in gaps] == sorted((g.missed for g in gaps), reverse=True)
    briefs = gap_briefs(conn, MockProvider(), T0)
    assert len(briefs) == 5 and all(lint_text(b.full_text()) == [] for b in briefs)


def test_allocator_ranks_by_whole_couples_and_small_samples_do_not_win():
    stats = {"search": (155, 410), "reddit": (122, 249), "word_of_mouth": (161, 293),
             "instagram": (2, 2), "product_hunt": (55, 205)}
    rows = {r.source: r for r in allocate(stats, 0.44)}
    assert rows["instagram"].seat_rate == pytest.approx(0.75)   # Beta(1+2, 1+0), not 100%
    assert rows["instagram"].high - rows["instagram"].low > rows["search"].high - rows["search"].low
    assert sum(r.minutes for r in rows.values()) == settings()["find"]["founder_minutes_per_week"]
    assert rows["product_hunt"].minutes == 0   # a launch can't be repeated every week
    assert all(r.minutes > 0 for s, r in rows.items() if s != "product_hunt")
    assert allocate(stats, 0.44) == allocate(stats, 0.44)


def test_allocator_handles_no_data():
    assert sum(r.minutes for r in allocate({}, None)) == settings()["find"]["founder_minutes_per_week"]
