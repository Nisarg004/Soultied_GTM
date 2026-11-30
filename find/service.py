"""Find's storage and workflow. It only ever makes drafts: the founder posts by hand."""
from __future__ import annotations

import json
import secrets
import sqlite3
from collections import Counter
from datetime import date, datetime, timedelta

from pydantic import BaseModel

from find.calendar import PostCopy, PostDraft, content_items, plan_calendar
from find.gaps import GapBrief, Brief, find_gaps, load_queries, template_brief
from find.reply import draft_reply
from find.score import Score, find_config, score_post, scrub
from find.sources.post import Post
from find.write import TEXT, TEXT_LIST, json_schema, templates, voice, write
from gtm.config import ROOT, settings
from gtm.guard import lint_public, lint_text
from gtm.llm.base import Provider
from gtm.schema import iso

STATUSES = ("draft", "posted_by_hand", "skipped")


class ReadyPost(BaseModel):
    id: int
    source: str
    url: str
    text: str
    is_fixture: bool
    score: Score
    draft_id: str | None
    reply: str | None


def fixture_posts() -> list[Post]:
    data = json.loads((ROOT / "find" / "fixtures" / "public_posts.json").read_text(encoding="utf-8"))
    return [Post.model_validate(p) for p in data["posts"]]


def _save_draft(conn: sqlite3.Connection, kind: str, post_id: int | None, draft_id: str, body: str,
                now: datetime) -> None:
    conn.execute(
        "INSERT INTO find_drafts (kind, post_id, draft_id, body, status, created_at) VALUES (?, ?, ?, ?, 'draft', ?)",
        (kind, post_id, draft_id, body, iso(now)))


def add_posts(conn: sqlite3.Connection, provider: Provider, posts: list[Post], now: datetime) -> int:
    """Clean, score and store new posts, and draft replies to the good ones. Returns how many were new."""
    added = 0
    sensitive = set(find_config()["sensitive_flags"])
    for post in posts:
        if conn.execute("SELECT 1 FROM find_posts WHERE url = ?", (post.url,)).fetchone():
            continue
        text = scrub(post.text)
        score = score_post(conn, provider, text, post.promo_allowed, now)
        reply, draft_id = None, secrets.token_hex(6)
        if not score.risk_flags and score.fit >= settings()["find"]["min_fit"]:
            reply = draft_reply(conn, provider, text, score, post.source, draft_id, now)
        kept = "" if sensitive & set(score.risk_flags) else text
        with conn:
            cursor = conn.execute(
                "INSERT OR IGNORE INTO find_posts (source, url, text, seen_at, score, is_fixture) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                (post.source, post.url, kept, iso(now), score.model_dump_json(), int(post.source == "fixture")))
            if not cursor.rowcount:
                continue
            added += 1
            if reply:
                _save_draft(conn, "reply", cursor.lastrowid, draft_id, reply, now)
    return added


def ready_posts(conn: sqlite3.Connection) -> list[ReadyPost]:
    """Posts with no risk flags that are still waiting, best fit first."""
    rows = conn.execute(
        "SELECT p.id, p.source, p.url, p.text, p.is_fixture, p.score, d.draft_id, d.body AS reply "
        "FROM find_posts p JOIN find_drafts d ON d.post_id = p.id AND d.kind = 'reply' "
        "WHERE d.status = 'draft'").fetchall()
    posts = [ReadyPost.model_validate(dict(r) | {"score": json.loads(r["score"])}) for r in rows]
    return sorted((p for p in posts if not p.score.risk_flags), key=lambda p: (-p.score.fit, p.id))


def hidden_counts(conn: sqlite3.Connection) -> dict[str, int]:
    """How many posts each risk flag hid. The founder sees only these counts, never the posts."""
    return dict(Counter(
        flag for r in conn.execute("SELECT score FROM find_posts") for flag in json.loads(r["score"])["risk_flags"]))


def mark(conn: sqlite3.Connection, draft_id: str, status: str) -> None:
    if status not in STATUSES:
        raise ValueError(f"unknown status: {status}")
    with conn:
        conn.execute("UPDATE find_drafts SET status = ? WHERE draft_id = ?", (status, draft_id))


def purge(conn: sqlite3.Connection, now: datetime) -> int:
    """Delete posts past the retention limit, along with their replies."""
    cutoff = iso(now - timedelta(days=settings()["find"]["retention_days"]))
    with conn:
        conn.execute("DELETE FROM find_drafts WHERE post_id IN (SELECT id FROM find_posts WHERE seen_at < ?)", (cutoff,))
        return conn.execute("DELETE FROM find_posts WHERE seen_at < ?", (cutoff,)).rowcount


POST_SCHEMA = json_schema(title=TEXT, script=TEXT_LIST, caption=TEXT)
BRIEF_SCHEMA = json_schema(title=TEXT, sections=TEXT_LIST, honest_note=TEXT)


def calendar_drafts(conn: sqlite3.Connection, provider: Provider, today: date, now: datetime) -> list[PostDraft]:
    """Drafts for the next three weeks. Each slot is written once, then reused."""
    label = templates()["posts"]["label"]
    items, drafts = content_items(), []
    for slot in plan_calendar(today):
        key = f"post-{slot.day}-{slot.content_id}"
        row = conn.execute("SELECT body FROM find_drafts WHERE draft_id = ?", (key,)).fetchone()
        if row:
            drafts.append(PostDraft.model_validate_json(row["body"]))
            continue
        item = items[slot.content_id]
        fallback = PostCopy(title=item["title"], script=item["script"],
                            caption=f"{slot.moment_line} {item['caption']}".strip())

        def problems(copy: PostCopy) -> list[str]:
            return lint_public("\n".join([copy.title, *copy.script, copy.caption, label]), ai_label=True)

        prompt = (
            f"{voice()}\n\nWrite one Instagram {slot.format} starring Aanya and Rohan, Soultied's made-up couple. "
            "Use pixel art only, with no photos or logos. Never say or suggest that they're real.\n"
            f"Season: {slot.moment_line or 'none'}\nUse only the facts in this example:\n"
            f"{fallback.model_dump_json(indent=1)}\nReturn a title, the script (one line per slide or shot) and a caption."
        )
        copy, made_by = write(conn, provider, "post", prompt, POST_SCHEMA, fallback, problems, now)
        draft = PostDraft(draft_id=key, day=slot.day, format=slot.format, copy_=copy, label=label,
                          ai_label=True, made_by=made_by)
        with conn:
            _save_draft(conn, "post", None, key, draft.model_dump_json(), now)
        drafts.append(draft)
    return drafts


def gap_briefs(conn: sqlite3.Connection, provider: Provider, now: datetime) -> list[GapBrief]:
    briefs = []
    for gap in find_gaps(load_queries()):
        key = f"brief-{gap.service or 'any'}-{gap.modifier}"
        row = conn.execute("SELECT body FROM find_drafts WHERE draft_id = ?", (key,)).fetchone()
        if row:
            briefs.append(GapBrief.model_validate_json(row["body"]).model_copy(update={"gap": gap}))
            continue
        fallback = template_brief(gap)
        prompt = (
            f"{voice()}\n\nWrite a brief for a helpful web page that answers these searches: {gap.queries}.\n"
            "Use only the facts in this example, and keep its honest_note:\n"
            f"{fallback.model_dump_json(indent=1)}"
        )
        brief, made_by = write(
            conn, provider, "brief", prompt, BRIEF_SCHEMA, fallback,
            lambda b: lint_text("\n".join([b.title, *b.sections, b.honest_note])), now)
        draft = GapBrief(draft_id=key, gap=gap, brief=brief, made_by=made_by)
        with conn:
            _save_draft(conn, "brief", None, key, draft.model_dump_json(), now)
        briefs.append(draft)
    return briefs
