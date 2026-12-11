"""The founder's Monday brief: what to decide this week, in plain words.

A dashboard shows numbers. This reads the same numbers and says what to do about them: a few decisions,
the safety and cost checks, and what it cannot tell you. It reads only counts and settings. It holds
no names, emails or user IDs, and it sends nothing.

    python -m gtm.brief        # writes out/monday_brief.html and out/monday_brief.md
"""
from __future__ import annotations

import argparse
import base64
import csv
import html
import json
import sqlite3
from datetime import datetime, timedelta
from functools import lru_cache
from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel

from find.allocator import allocate
from gtm import config
from gtm.clock import SharedClock
from gtm.config import ROOT, brand, load_env, load_yaml, settings
from gtm.db import connect
from gtm.metrics import dashboard
from gtm.review import queue

Kind = Literal["stop", "do", "ask"]


class Decision(BaseModel):
    kind: Kind
    title: str
    ask: str
    why: str
    numbers: list[str]
    time: str


class Check(BaseModel):
    name: str
    value: str
    limit: str
    ok: bool


class Brief(BaseModel):
    made_at: datetime
    simulated: bool
    headline: str
    leak: str
    decisions: list[Decision]
    checks: list[Check]
    limits: list[str]


@lru_cache
def words() -> dict[str, Any]:
    return load_yaml(ROOT / "gtm" / "templates" / "brief.yaml")


def pct(value: float) -> str:
    return f"{value:.0%}"


def age(delta: timedelta) -> str:
    hours = delta.total_seconds() / 3600
    return f"{hours * 60:.0f} minutes" if hours < 1 else (f"{hours:.0f} hours" if hours < 48 else f"{hours / 24:.0f} days")


def _read_json(path: Path) -> dict[str, Any] | None:
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else None


def _impact_lifts(path: Path) -> tuple[str, str] | None:
    """The seat lift (points) approved once a day, and sent on time, from the impact table."""
    if not path.exists():
        return None
    with path.open(encoding="utf-8") as file:
        rows = {r["Scenario"]: r for r in csv.DictReader(file)}
    column = "Seat lift, same couples on vs off (points)"
    if "Expected" in rows and "Expected, with Tier B" in rows:
        return rows["Expected"][column], rows["Expected, with Tier B"][column]
    return None


def checks(conn: sqlite3.Connection, now: datetime, withdrawals: int, sent: int, cost: float,
           oldest: timedelta | None) -> list[Check]:
    cfg = settings()["brief"]
    enough = sent >= cfg["min_messages_for_rate"]
    rate = withdrawals / sent if sent else 0.0
    stuck = conn.execute("SELECT COUNT(*) AS n FROM messages WHERE status IN ('failed', 'sending')").fetchone()["n"]
    unapproved = conn.execute("SELECT COUNT(*) AS n FROM messages WHERE status = 'sent' AND approved_at IS NULL").fetchone()["n"]
    waiting = oldest.total_seconds() / 3600 if oldest else 0.0
    return [
        Check(name="Consent withdrawals",
              value=(f"{withdrawals} people, {pct(rate)} of messages sent" if enough
                     else f"{withdrawals} people ({sent} sent, too few to judge)"),
              limit=f"under {pct(cfg['max_withdrawal_rate'])}", ok=not enough or rate <= cfg["max_withdrawal_rate"]),
        Check(name="AI spend", value=f"₹{cost:,.0f}", limit=f"under ₹{cfg['monthly_cost_cap_rupees']:,} a month",
              ok=cost <= cfg["monthly_cost_cap_rupees"]),
        Check(name="Sends that failed or got stuck", value=str(stuck), limit="none", ok=stuck == 0),
        Check(name="Oldest draft waiting", value=age(oldest) if oldest else "nothing waiting",
              limit=f"under {cfg['stale_queue_hours']} hours", ok=waiting <= cfg["stale_queue_hours"]),
        Check(name="Messages sent without approval", value=str(unapproved), limit="none, ever", ok=unapproved == 0),
    ]


def build(conn: sqlite3.Connection, now: datetime, out: Path | None = None) -> Brief:
    out, w, cfg = out or config.OUT, words(), settings()["brief"]
    d = dashboard(conn, now)
    f = d.funnel
    share = f["seated"] / f["built"] if f["built"] else 0.0
    done = [x for x in d.weeks if x.complete and x.built >= settings()["dashboard"]["min_sample"]]
    headline = (w["headline"]["with_week"].format(built=f["built"], seated=f["seated"], share=pct(share), whole=done[-1].whole)
                if done else w["headline"]["no_week"].format(built=f["built"], seated=f["seated"], share=pct(share)))
    never, not_joined = f["never_shared"], f["shared_not_joined"]
    leak_key = "none" if never + not_joined == 0 else ("never_shared" if never >= not_joined else "not_joined")
    leak = w["leak"][leak_key].format(a=never, b=not_joined)

    groups = queue(conn)
    messages = [m for g in groups for m in g.messages]
    texts = len({m.variant_id if m.variant_id is not None else f"m{m.id}" for m in messages})
    oldest = now - min(m.created_at for m in messages) if messages else None
    board = checks(conn, now, d.withdrawals, d.messages.get("sent", 0), d.llm_cost_inr, oldest)
    failed = [c for c in board if not c.ok]

    decisions: list[Decision] = []
    if failed:
        s = w["stop"]
        decisions.append(Decision(kind="stop", title=s["title"], ask=s["ask"],
                                  why=s["why"] + " Over its limit: " + "; ".join(c.name.lower() for c in failed) + ".",
                                  numbers=[f"{c.name}: {c.value} (limit: {c.limit})" for c in failed], time="5 minutes."))

    page = cfg["page"]
    doorway = _read_json(out / "doorway.json")
    p = w["partner_page"]
    numbers = [p["missing"]]
    if doorway:
        exp = doorway["scenarios"]["expected"]
        numbers = [t.format(a=pct(exp["true_rate"][doorway["control"]]), c=pct(exp["true_rate"][page]), page=page,
                            invites=f"{doorway['invites_per_week']:.0f}", win=pct(exp["calls"]["ship"]),
                            harm=settings()["doorway"]["test"]["harm_points"]) for t in p["numbers"]]
    partner = Decision(kind="do", title=p["title"].format(ship_share=pct(cfg["ship_share"])),
                       ask=p["ask"].format(canary=pct(cfg["canary_share"])), why=p["why"].format(page=page),
                       numbers=numbers, time=p["time"])

    a = w["approvals"]
    lifts = _impact_lifts(out / "impact.csv")
    numbers = [a["numbers"][0].format(oldest=age(oldest) if oldest else a["empty"].lower().rstrip("."))]
    if lifts:
        numbers.append(a["numbers"][1].format(v1=lifts[0], tier_b=lifts[1]))
    approvals = Decision(kind="do", title=a["title"], ask=a["ask"].format(groups=len(groups), texts=texts) if groups else a["empty"],
                         why=a["why"], numbers=numbers, time=a["time"])

    fi = w["find"]
    plan = [r for r in allocate({s: (arm.seated, arm.n) for s, arm in d.by_source.items()}, d.week2_rate) if r.minutes > 0]
    plan.sort(key=lambda r: -r.minutes)
    find = Decision(kind="do", title=fi["title"].format(minutes=settings()["find"]["founder_minutes_per_week"]), ask=fi["ask"],
                    why=fi["why"], time=fi["time"], numbers=[
                        fi["line"].format(source=r.source.replace("_", " ").capitalize(), minutes=r.minutes,
                                          rate=pct(r.seat_rate), low=pct(r.low), high=pct(r.high)) for r in plan])
    ask = Decision(kind="ask", title=w["asks"]["title"], ask=w["asks"]["ask"], why=w["asks"]["why"],
                   numbers=list(w["asks"]["list"]), time=w["asks"]["time"])

    # Fix the biggest leak first: if invites aren't being sent, approvals matter most; otherwise the partner's page does.
    middle = [approvals, partner] if leak_key == "never_shared" else [partner, approvals]
    decisions += [*middle, find, ask]
    return Brief(made_at=now, simulated=SharedClock(conn).is_simulated(), headline=headline, leak=leak,
                 decisions=decisions, checks=board, limits=list(w["limits"]))


# --- output ----------------------------------------------------------------------------------------

STYLE = """
@font-face {{ font-family: 'Pixelify Sans'; src: url({font}) format('truetype'); font-weight: 400 700; }}
* {{ box-sizing: border-box; border-radius: 0; font-family: inherit; }}
h1, h2, h3, .chip {{ font-family: 'Pixelify Sans'; font-variant-ligatures: none; }}
body {{ font-family: {body_font}; -webkit-font-smoothing: antialiased; margin: 0; background: {paper}; color: {ink}; padding: 24px 16px 48px; }}
main {{ max-width: 860px; margin: 0 auto; }}
h1 {{ font-size: 38px; margin: 0 0 6px; }}
h2 {{ font-size: 22px; margin: 26px 0 10px; }}
p, li {{ font-size: 17px; line-height: 1.5; }}
.sub {{ color: {cocoa}; margin: 0 0 12px; }}
.banner {{ border-left: 8px solid {butter}; background: {paper_light}; padding: 10px 14px; margin: 12px 0; }}
.card {{ background: {paper_light}; border: 4px solid {ink}; box-shadow: 6px 6px 0 {cocoa}; padding: 16px 18px; margin: 0 0 18px; }}
.card h3 {{ font-size: 21px; margin: 6px 0 6px; }}
.chip {{ display: inline-block; border: 3px solid {ink}; padding: 1px 10px; font-size: 14px; letter-spacing: 1px; text-transform: uppercase; }}
.stop {{ background: {terracotta}; color: {paper_light}; }}
.do {{ background: {sage}; }}
.ask {{ background: {paper}; }}
.time {{ color: {cocoa}; font-size: 15px; margin: 8px 0 0; }}
ul {{ margin: 8px 0; padding-left: 22px; }}
table {{ border-collapse: collapse; width: 100%; background: {paper_light}; border: 4px solid {ink}; }}
th, td {{ border: 2px solid {ink}; padding: 8px 10px; text-align: left; font-size: 16px; }}
.ok {{ background: {sage}; }}
.bad {{ background: {terracotta}; color: {paper_light}; }}
"""


def render_html(brief: Brief) -> str:
    w, esc = words(), html.escape
    font = "data:font/ttf;base64," + base64.b64encode((ROOT / brand()["font"]).read_bytes()).decode()
    parts = [f"<h1>{esc(w['title'])}</h1>",
             f"<p class='sub'>Week of {brief.made_at:%d %B %Y}. {esc(w['promise'].format(minutes=settings()['brief']['minutes']))}</p>"]
    if brief.simulated:
        parts.append(f"<div class='banner'>{esc(w['simulated'])}</div>")
    parts.append(f"<div class='card'><p>{esc(brief.headline)}</p><p>{esc(brief.leak)}</p></div>")
    for i, d in enumerate(brief.decisions, 1):
        items = "".join(f"<li>{esc(n)}</li>" for n in d.numbers)
        parts.append(
            f"<div class='card'><span class='chip {d.kind}'>{esc(w['kinds'][d.kind])} · {i}</span><h3>{esc(d.title)}</h3>"
            f"<p><b>{esc(d.ask)}</b></p><p>{esc(d.why)}</p><ul>{items}</ul><p class='time'>{esc(d.time)}</p></div>")
    rows = "".join(f"<tr><td>{esc(c.name)}</td><td>{esc(c.value)}</td><td>{esc(c.limit)}</td>"
                   f"<td class='{'ok' if c.ok else 'bad'}'>{'OK' if c.ok else 'OVER'}</td></tr>" for c in brief.checks)
    parts.append(f"<h2>{esc(w['checks_title'])}</h2><table><tr><th>Check</th><th>Now</th><th>Limit</th><th></th></tr>{rows}</table>")
    parts.append(f"<h2>{esc(w['limits_title'])}</h2><ul>{''.join(f'<li>{esc(x)}</li>' for x in brief.limits)}</ul>")
    style = STYLE.format(font=font, body_font=brand()["body_font"], **brand()["palette"])
    return (f"<!doctype html><html lang='en'><head><meta charset='utf-8'><meta name='viewport' content='width=device-width, initial-scale=1'>"
            f"<title>{esc(w['title'])}</title><style>{style}</style></head><body><main>{''.join(parts)}</main></body></html>")


def render_markdown(brief: Brief) -> str:
    w = words()
    lines = [f"# {w['title']}", "", f"Week of {brief.made_at:%d %B %Y}. {w['promise'].format(minutes=settings()['brief']['minutes'])}", ""]
    if brief.simulated:
        lines += [f"> {w['simulated']}", ""]
    lines += [brief.headline, "", brief.leak, ""]
    for i, d in enumerate(brief.decisions, 1):
        lines += [f"## {i}. [{w['kinds'][d.kind]}] {d.title}", "", f"**{d.ask}**", "", d.why, "", *[f"- {n}" for n in d.numbers], "", f"_{d.time}_", ""]
    lines += [f"## {w['checks_title']}", "", "| Check | Now | Limit | |", "|---|---|---|---|"]
    lines += [f"| {c.name} | {c.value} | {c.limit} | {'OK' if c.ok else 'OVER'} |" for c in brief.checks]
    lines += ["", f"## {w['limits_title']}", "", *[f"- {x}" for x in brief.limits], ""]
    return "\n".join(lines)


def main() -> None:
    argparse.ArgumentParser(description=__doc__).parse_args()
    load_env()
    conn = connect()
    brief = build(conn, SharedClock(conn).now())
    config.OUT.mkdir(parents=True, exist_ok=True)
    (config.OUT / "monday_brief.html").write_text(render_html(brief), encoding="utf-8")
    (config.OUT / "monday_brief.md").write_text(render_markdown(brief), encoding="utf-8")
    print(render_markdown(brief))
    print("Wrote out/monday_brief.html and out/monday_brief.md")


if __name__ == "__main__":
    main()
