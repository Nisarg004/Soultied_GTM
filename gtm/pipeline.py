"""The machine's loop: state -> triggers -> policy -> drafts, and approved drafts -> outbox."""
from __future__ import annotations

import json
import logging
import secrets
import smtplib
import sqlite3
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from pydantic import BaseModel

from gtm import config
from gtm.audit import log_decision, log_outcome
from gtm.clock import SharedClock
from gtm.config import settings
from gtm.consent import has_consent
from gtm.factory import Factory, Message, Person, Variant, fill, shared_text, specs
from gtm.guard import price_group
from gtm.links import tag
from gtm.llm.base import Provider
from gtm.outbox import deliver
from gtm.policy import Decision, PolicyContext, decide
from gtm.render.room_card import LOOKS, render_card
from gtm.schema import Stage, from_iso, iso
from gtm.state import PlaceState, load_state, load_states
from gtm.triggers import PRIORITY, SEAT, WEEK1, Intent, find_intents, still_relevant

log = logging.getLogger(__name__)
SHARED_CARDS = "shared"   # cards with no name on them, reused by many places


class TickResult(BaseModel):
    drafted: int = 0
    held_out: int = 0
    rejected: int = 0
    sent: int = 0
    cancelled: int = 0
    errors: int = 0


def family(trigger: str) -> tuple[str, ...]:
    """Messages that replace each other: only the newest unapproved one is worth sending."""
    return next((group for group in (SEAT, WEEK1) if trigger in group), (trigger,))


def context(conn: sqlite3.Connection, users: list[str], now: datetime, planned: bool) -> PolicyContext:
    """What the rules need to know. `planned` also counts approved messages that haven't gone out yet."""
    sent: dict[str, list[datetime]] = {}
    for user in users:
        times = [r["sent_at"] for r in conn.execute(
            "SELECT sent_at FROM messages WHERE user_id = ? AND status = 'sent' AND sent_at >= ?",
            (user, iso(now - timedelta(days=2))))]
        if planned:
            times += [r["send_at"] for r in conn.execute(
                "SELECT send_at FROM messages WHERE user_id = ? AND status = 'approved'", (user,))]
        sent[user] = [from_iso(t) for t in times]
    return PolicyContext(consented=lambda u, c, p: has_consent(conn, u, c, p), sent_at=sent)


def _cancel(conn: sqlite3.Connection, message: sqlite3.Row, now: datetime, reason: str) -> None:
    conn.execute("UPDATE messages SET status = 'cancelled', status_reason = ? WHERE id = ?", (reason, message["id"]))
    log_outcome(conn, now, message, "cancel", "cancelled", reason)


def clean_queue(conn: sqlite3.Connection, now: datetime) -> int:
    """Cancel drafts that have expired or whose moment has passed."""
    waiting = conn.execute("SELECT * FROM messages WHERE status IN ('pending', 'approved')").fetchall()
    states = load_states(conn, {m["place_id"] for m in waiting})
    count = 0
    with conn:
        for m in waiting:
            state = states.get(m["place_id"])
            if m["expires_at"] <= iso(now):
                reason = "expired"
            elif state is None or not still_relevant(m["trigger"], m["occurrence"], state, now):
                reason = "no_longer_relevant"
            else:
                continue
            _cancel(conn, m, now, reason)
            count += 1
    return count


def active_places(conn: sqlite3.Connection, now: datetime) -> list[str]:
    since = iso(now - timedelta(days=settings()["pipeline"]["lookback_days"]))
    return [r["place_id"] for r in conn.execute(
        "SELECT DISTINCT place_id FROM raw_events WHERE place_id IS NOT NULL AND at >= ? "
        "UNION SELECT place_id FROM place_state WHERE stage = ?", (since, Stage.PLUS))]


def _profile(conn: sqlite3.Connection, user_id: str | None) -> sqlite3.Row | None:
    return conn.execute("SELECT name, colourway FROM profiles WHERE user_id = ?", (user_id,)).fetchone()


def _facts(conn: sqlite3.Connection, state: PlaceState, user_id: str) -> dict[str, str]:
    """This couple's own details. They're filled in on this computer and never reach a prompt."""
    other = _profile(conn, next((u for u in state.members() if u != user_id), None))
    joined = state.joined_at
    movies = [m.at for m in state.movie_nights if joined and m.at >= joined]
    facts = {
        "other": (other["name"] if other else None) or "",
        "limit": state.limits_hit[-1].detail if state.limits_hit else "",
        "letters": str(len(state.letters)), "movies": str(len(movies)),
    }
    if state.letters or movies:
        newest_letter, newest_movie = max(state.letters, default=None), max(movies, default=None)
        movie_is_last = newest_letter is None or (newest_movie is not None and newest_movie > newest_letter)
        facts["last_moment"] = "movie_night" if movie_is_last else "letter"
    if state.plus_until:
        local = state.plus_until.astimezone(ZoneInfo(state.zone_of(user_id)[0]))
        facts["end_day"] = f"{local:%A} {local.day} {local:%B}"
    return facts


def _room_card(conn: sqlite3.Connection, state: PlaceState, draft_id: str) -> str:
    profile = _profile(conn, state.inviter_id)
    name = profile["name"] if profile else None
    if profile and profile["colourway"] is not None:
        look = int(profile["colourway"])
    else:
        look = sum(state.place_id.encode())
    look %= len(LOOKS)
    folder = config.OUT / "cards"
    if name:
        return str(render_card(name, look, folder, draft_id)[0])
    ready = folder / SHARED_CARDS / f"look-{look}-square.png"
    if not ready.exists():
        render_card(None, look, folder / SHARED_CARDS, f"look-{look}")
    return str(ready)


def _share_link(state: PlaceState, trigger: str, draft_id: str) -> str:
    if trigger == "S2":
        return tag(settings()["links"]["watch"], trigger, draft_id)
    if trigger in SEAT:
        return tag(state.invite_url, trigger, draft_id) if state.invite_url else shared_text()["invite_placeholder"]
    return tag(settings()["links"]["base"], "referral", draft_id)


def _draft(conn: sqlite3.Connection, variant: Variant, intent: Intent, state: PlaceState,
           d: Decision, group_id: str, now: datetime) -> None:
    assert d.send_at is not None and d.channel is not None
    draft_id = secrets.token_hex(6)
    country = state.country_of(d.user_id)
    profile = _profile(conn, d.user_id)
    person = Person(name=profile["name"] if profile else None, country=country)
    facts = _facts(conn, state, d.user_id)
    link = tag(settings()["links"]["base"], intent.trigger, draft_id)
    share_link = _share_link(state, intent.trigger, draft_id)
    message = fill(variant.copy_, intent.trigger, person, facts, link, share_link)
    provenance = dict(variant.provenance)
    if message.problems:   # e.g. a long name pushed the text over its limit
        provenance |= {"fallback": True, "fallback_reason": "filled_text_failed: " + ", ".join(message.problems)}
        message = fill(specs()[intent.trigger].fallback, intent.trigger, Person(country=country),
                       {**facts, "other": ""}, link, share_link)
    if message.problems:
        raise ValueError(f"the {intent.trigger} template failed its checks: {message.problems}")
    expires = max(now, d.send_at) + timedelta(hours=settings()["message_expiry_hours"][intent.trigger])
    if intent.trigger == "K2" and state.plus_until:
        expires = min(expires, state.plus_until)
    card = _room_card(conn, state, draft_id) if intent.trigger in SEAT else None
    conn.execute(
        "INSERT INTO messages (place_id, trigger, occurrence, role, user_id, channel, send_at, expires_at,"
        " created_at, status, variant_id, content, provenance, why, draft_id, card_path, deferred, group_id)"
        " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'pending', ?, ?, ?, ?, ?, ?, ?, ?)",
        (intent.place_id, intent.trigger, intent.occurrence, d.role, d.user_id, d.channel, iso(d.send_at),
         iso(expires), iso(now), variant.id, message.model_dump_json(), json.dumps(provenance), intent.why,
         draft_id, card, int(d.deferred), group_id),
    )


def _handle(conn: sqlite3.Connection, factory: Factory, intent: Intent, state: PlaceState,
            now: datetime, result: TickResult) -> None:
    known = conn.execute(
        "SELECT 1 FROM intents WHERE place_id = ? AND trigger = ? AND occurrence = ?",
        (intent.place_id, intent.trigger, intent.occurrence)).fetchone()
    if known:
        return
    group = family(intent.trigger)
    marks = ",".join("?" * len(group))
    related = conn.execute(
        f"SELECT * FROM messages WHERE place_id = ? AND trigger IN ({marks}) AND status IN ('pending', 'approved')",
        (intent.place_id, *group)).fetchall()
    if any(m["status"] == "approved" for m in related):
        return   # an approved one is about to go out, so look again on the next scan
    # Write the copy before opening a transaction, because it may call an LLM.
    decisions = decide(intent, state, context(conn, intent.user_ids, now, planned=True), now)
    sends = [d for d in decisions if d.action == "send"]
    variants: dict[tuple[str, str], Variant] = {}
    for d in sends:
        key = (price_group(state.country_of(d.user_id)), d.channel or "in_app")
        if key not in variants:
            variants[key] = factory.variant(intent.trigger, key[0], state.source or "unknown", key[1], now)
    group_id = secrets.token_hex(6)
    with conn:   # all or nothing, so a failed draft is tried again on the next scan
        for d in decisions:
            log_decision(conn, now, intent.place_id, intent.trigger, intent.occurrence, "draft", d, intent.why)
        conn.execute(
            "INSERT INTO intents (place_id, trigger, occurrence, at, outcome) VALUES (?, ?, ?, ?, ?)",
            (intent.place_id, intent.trigger, intent.occurrence, iso(now),
             "send" if sends else decisions[0].action))
        if sends:
            for m in related:
                _cancel(conn, m, now, "superseded")
        for d in sends:
            variant = variants[(price_group(state.country_of(d.user_id)), d.channel or "in_app")]
            _draft(conn, variant, intent, state, d, group_id, now)
    result.cancelled += len(related) if sends else 0
    result.drafted += len(sends)
    result.held_out += sum(d.action == "hold_out" for d in decisions)
    result.rejected += sum(d.action == "reject" for d in decisions)


def tick(conn: sqlite3.Connection, provider: Provider, now: datetime,
         clock: SharedClock | None = None) -> TickResult:
    """One scan. Safe to run as often as you like."""
    result = TickResult(cancelled=clean_queue(conn, now))
    factory = Factory(conn, provider)
    for state in load_states(conn, active_places(conn, now)).values():
        for intent in find_intents(state, now):
            try:
                _handle(conn, factory, intent, state, now, result)
            except Exception:   # one couple's failure must not stop everyone else's messages
                log.exception("Could not handle %s for %s", intent.trigger, state.place_id)
                result.errors += 1
    result.sent = dispatch(conn, now)
    sync_demo_pause(conn, clock)
    return result


def demo_places() -> list[str]:
    return list(settings()["holdout"]["overrides"])


def sync_demo_pause(conn: sqlite3.Connection, clock: SharedClock | None) -> None:
    """Freeze simulated time while a demo couple's draft waits for the founder, then let it run again."""
    if clock is None or not clock.is_simulated() or not settings()["clock"]["pause_on_demo_draft"]:
        return
    places = demo_places()
    waiting = conn.execute(
        f"SELECT 1 FROM messages WHERE status = 'pending' AND place_id IN ({','.join('?' * len(places))})",
        places).fetchone()
    flag = conn.execute("SELECT 1 FROM kv WHERE key = 'auto_paused'").fetchone()
    with conn:
        if waiting and not clock.paused():
            conn.execute("INSERT OR REPLACE INTO kv (key, value) VALUES ('auto_paused', '1')")
        elif not waiting and flag:
            conn.execute("DELETE FROM kv WHERE key = 'auto_paused'")
    if waiting:
        clock.pause()
    elif flag:   # only undo our own pause, never one the founder chose
        clock.resume()


def dispatch(conn: sqlite3.Connection, now: datetime) -> int:
    """Send approved messages that are due, after checking every rule again."""
    due = conn.execute(
        "SELECT DISTINCT group_id, trigger FROM messages WHERE status = 'approved' AND send_at <= ?",
        (iso(now),)).fetchall()
    due.sort(key=lambda r: PRIORITY.index(r["trigger"]))
    return sum(_dispatch_group(conn, row["group_id"], now) for row in due)


def _dispatch_group(conn: sqlite3.Connection, group_id: str, now: datetime) -> int:
    messages = {m["user_id"]: m for m in conn.execute(
        "SELECT * FROM messages WHERE group_id = ? AND status = 'approved' AND send_at <= ?", (group_id, iso(now)))}
    if not messages:
        return 0
    with conn:   # checked here too, in case the hourly scan has stopped
        for user, m in list(messages.items()):
            if m["expires_at"] <= iso(now):
                _cancel(conn, m, now, "expired")
                del messages[user]
    if not messages:
        return 0
    first = next(iter(messages.values()))
    state = load_state(conn, first["place_id"])
    if state is None or not still_relevant(first["trigger"], first["occurrence"], state, now):
        with conn:
            for m in messages.values():
                _cancel(conn, m, now, "no_longer_relevant")
        return 0
    intent = Intent(trigger=first["trigger"], place_id=first["place_id"], occurrence=first["occurrence"],
                    user_ids=list(messages), why=first["why"])
    sent = 0
    for d in decide(intent, state, context(conn, list(messages), now, planned=False), now):
        m = messages[d.user_id]
        if d.action != "send" or d.send_at is None:
            with conn:
                _cancel(conn, m, now, d.reason_code)
        elif d.send_at > now:
            with conn:
                conn.execute("UPDATE messages SET send_at = ?, deferred = 1 WHERE id = ?", (iso(d.send_at), m["id"]))
                log_decision(conn, now, m["place_id"], m["trigger"], m["occurrence"], "send", d)
        else:
            # A card the founder approved as a card stays one, even if consent was given since.
            channel = "in_app" if "in_app" in (m["channel"], d.channel) else d.channel or "in_app"
            sent += _send(conn, m, channel, now)
    return sent


def _send(conn: sqlite3.Connection, m: sqlite3.Row, channel: str, now: datetime) -> int:
    """Claim the message first, so two processes can never send it twice."""
    with conn:
        claimed = conn.execute(
            "UPDATE messages SET status = 'sending', channel = ? WHERE id = ? AND status = 'approved'",
            (channel, m["id"])).rowcount
    if not claimed:
        return 0
    try:
        mode = deliver(conn, m["user_id"], channel, Message.model_validate_json(m["content"]), m["card_path"])
    except (smtplib.SMTPException, OSError, ValueError) as exc:
        with conn:
            conn.execute("UPDATE messages SET status = 'failed', status_reason = ? WHERE id = ?",
                         (type(exc).__name__, m["id"]))
            log_outcome(conn, now, m, "send", "failed", "delivery_failed")
        return 0
    with conn:
        conn.execute("UPDATE messages SET status = 'sent', sent_at = ? WHERE id = ?", (iso(now), m["id"]))
        conn.execute("INSERT INTO outbox (message_id, channel, mode, at) VALUES (?, ?, ?, ?)",
                     (m["id"], channel, mode, iso(now)))
        log_outcome(conn, now, m, "send", "sent", mode)
    return 1
