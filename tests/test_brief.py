"""The founder's Monday brief."""
from __future__ import annotations

import json
import re
from datetime import timedelta

from gtm.brief import Brief, build, checks, render_html, render_markdown
from gtm.config import brand
from gtm.llm.mock import MockProvider
from gtm.pipeline import tick
from gtm.state import ingest
from tests.conftest import T0, ev

NOW = T0 + timedelta(hours=8)


def seeded(conn) -> None:
    """Two rooms that never shared and one that shared but isn't joined; drafts drafted."""
    ingest(conn, [
        ev("place_created", place="plc_a", user="usr_secret_a"),
        ev("place_created", place="plc_b", user="usr_secret_b"),
        ev("place_created", place="plc_c", user="usr_secret_c"),
        ev("invite_shared", hours=0.2, place="plc_c", user="usr_secret_c"),
    ], T0)
    tick(conn, MockProvider(), NOW)


def insert_message(conn, status: str, approved: bool) -> None:
    with conn:
        conn.execute(
            "INSERT INTO messages (place_id, trigger, occurrence, role, user_id, channel, send_at, expires_at, created_at, "
            "status, content, provenance, why, draft_id, approved_at, group_id) "
            "VALUES ('plc_x','S1','1','inviter','usr_x','email',?,?,?,?, '{}','{}','why',?,?,'g1')",
            (T0.isoformat(), NOW.isoformat(), T0.isoformat(), status, f"d-{status}-{approved}",
             T0.isoformat() if approved else None))


def test_an_empty_database_still_gives_a_sensible_brief(conn, tmp_path) -> None:
    brief = build(conn, NOW, out=tmp_path)
    assert brief.headline.startswith("0 rooms built") and "No rooms are waiting" in brief.leak
    assert [d.kind for d in brief.decisions][-1] == "ask" and all(c.ok for c in brief.checks)


def test_the_headline_and_the_biggest_leak_match_the_dashboard(conn, tmp_path) -> None:
    seeded(conn)
    brief = build(conn, NOW, out=tmp_path)
    assert brief.headline.startswith("3 rooms built. 0 got their second person")
    assert "never sent: 2, against 1 sent but not joined" in brief.leak


def test_decisions_follow_the_biggest_leak(conn, tmp_path) -> None:
    seeded(conn)   # more invites were never sent than were sent and not joined
    first = build(conn, NOW, out=tmp_path).decisions[0]
    assert first.title.startswith("Approve")
    ingest(conn, [ev("invite_shared", hours=0.3, place=p, user=f"usr_secret_{p[-1]}") for p in ("plc_a", "plc_b")], T0)
    assert build(conn, NOW, out=tmp_path).decisions[0].title.startswith("Ship the new partner page")


def test_a_check_over_its_limit_puts_stop_first(conn, tmp_path) -> None:
    seeded(conn)
    insert_message(conn, "sent", approved=False)   # a message that went out with nobody's approval
    brief = build(conn, NOW, out=tmp_path)
    assert brief.decisions[0].kind == "stop" and "without approval" in brief.decisions[0].why
    assert any(not c.ok and c.name == "Messages sent without approval" for c in brief.checks)


def test_withdrawals_only_count_once_enough_messages_have_gone_out(conn) -> None:
    few = checks(conn, NOW, withdrawals=3, sent=10, cost=0, oldest=None)[0]
    many = checks(conn, NOW, withdrawals=3, sent=100, cost=0, oldest=None)[0]
    assert few.ok and "too few to judge" in few.value
    assert not many.ok and "3%" in many.value


def test_spend_over_the_cap_and_a_stale_queue_are_flagged(conn) -> None:
    board = {c.name: c for c in checks(conn, NOW, 0, 0, cost=4500, oldest=timedelta(hours=30))}
    assert not board["AI spend"].ok and not board["Oldest draft waiting"].ok


def test_the_partner_page_numbers_come_from_the_test_results_when_they_exist(conn, tmp_path) -> None:
    missing = build(conn, NOW, out=tmp_path).decisions
    assert any("make doorway" in n for d in missing for n in d.numbers)
    (tmp_path / "doorway.json").write_text(json.dumps({
        "control": "A", "invites_per_week": 147.9,
        "scenarios": {"expected": {"true_rate": {"A": 0.48, "C": 0.53}, "calls": {"ship": 0.4}}}}), encoding="utf-8")
    numbers = " ".join(n for d in build(conn, NOW, out=tmp_path).decisions for n in d.numbers)
    assert "48% of invites joined within 72 hours today, 53% with page C" in numbers and "148 invites a week" in numbers


def test_the_brief_holds_no_personal_data(conn, tmp_path) -> None:
    seeded(conn)
    brief = build(conn, NOW, out=tmp_path)
    for text in (render_html(brief), render_markdown(brief), brief.model_dump_json()):
        assert not re.search(r"usr_|plc_|secret|[\w.+-]+@[\w-]+\.\w+", text)


def test_the_page_is_plain_safe_html_in_the_brand(conn, tmp_path) -> None:
    seeded(conn)
    page = render_html(build(conn, NOW, out=tmp_path))
    allowed = {v.lower() for v in brand()["palette"].values()}
    assert {c.lower() for c in re.findall(r"#[0-9a-fA-F]{6}\b", page)} <= allowed
    assert {f.strip() for f in re.findall(r"font-family:\s*([^;}]+)", page)} <= {"'Pixelify Sans'", "inherit", brand()["body_font"]}
    assert "<script" not in page and "http://" not in page and "<img" not in page


def test_user_looking_text_is_escaped(conn, tmp_path) -> None:
    brief = Brief.model_validate({**build(conn, NOW, out=tmp_path).model_dump(), "headline": "<b>x</b> & y"})
    page = render_html(brief)
    assert "<b>x</b>" not in page and "&lt;b&gt;x&lt;/b&gt; &amp; y" in page


def test_the_brief_says_what_it_cannot_tell_you(conn, tmp_path) -> None:
    brief = build(conn, NOW, out=tmp_path)
    assert len(brief.limits) >= 3 and any("assumption" in x for x in brief.limits)
