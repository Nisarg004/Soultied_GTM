"""Build docs/deck.pdf (10 slides). Impact numbers come from out/impact.csv. Needs Google Chrome."""
from __future__ import annotations

import csv
import shutil
import subprocess
import sys
from pathlib import Path

from gtm import config
from gtm.config import ROOT, assumptions, brand
from gtm.render.room_card import render_card

CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
DOCS = ROOT / "docs"
FOOT = "Every couple and result is simulated, calibrated to the case appendix (page 13). Aanya and Rohan are fictional."
NAMES = {"search": "Search", "instagram": "Instagram", "reddit": "Reddit",
         "product_hunt": "Product Hunt", "word_of_mouth": "Word of mouth"}

CSS = """
@font-face { font-family: 'Pixelify Sans'; src: url('%(font)s'); font-weight: 400 700; }
@page { size: 1280px 720px; margin: 0; }
* { box-sizing: border-box; font-family: 'Pixelify Sans'; font-variant-ligatures: none; }
body { margin: 0; color: %(ink)s; -webkit-print-color-adjust: exact; }
section { width: 1280px; height: 720px; padding: 46px 64px 54px; background: %(paper)s; position: relative;
  overflow: hidden; page-break-after: always; }
section:last-child { page-break-after: auto; }
section.night { background: %(starlight)s; color: %(paper_light)s; }
h1 { font-size: 45px; line-height: 1.1; margin: 0 0 22px; }
p, li, td, th { font-size: 22px; line-height: 1.34; } p { margin: 0 0 14px; }
ul { margin: 0; padding-left: 24px; } li { margin-bottom: 9px; } li::marker { color: %(terracotta)s; }
.cols { display: grid; gap: 34px; grid-template-columns: 1fr 1fr; align-items: start; }
.three { grid-template-columns: 1fr 1fr 1fr; gap: 24px; }
.box { background: %(paper_light)s; color: %(ink)s; border: 4px solid %(ink)s; box-shadow: 7px 7px 0 %(cocoa)s;
  padding: 18px 22px; }
.box > b { font-size: 24px; }
.big { font-size: 58px; line-height: 1; font-weight: 700; color: %(terracotta)s; margin-bottom: 6px; }
table { border-collapse: collapse; width: 100%%; background: %(paper_light)s; border: 4px solid %(ink)s; }
th, td { border: 2px solid %(ink)s; padding: 8px 12px; text-align: left; }
th { background: %(ink)s; color: %(paper_light)s; font-weight: 500; }
.small td, .small th { font-size: 18px; padding: 7px 10px; }
.hi td { background: %(butter)s; }
img { display: block; max-width: 100%%; border: 4px solid %(ink)s; }
.tight li { font-size: 20px; margin-bottom: 4px; }
.flow { display: flex; align-items: stretch; gap: 12px; margin-bottom: 24px; }
.flow .box { flex: 1; padding: 13px; font-size: 18px; box-shadow: 4px 4px 0 %(cocoa)s; }
.flow b { display: block; font-size: 21px; margin-bottom: 4px; }
.note { border-left: 8px solid %(butter)s; background: %(paper_light)s; color: %(ink)s; padding: 12px 18px;
  font-size: 21px; margin-top: 18px; }
footer { position: absolute; left: 64px; right: 64px; bottom: 16px; font-size: 14px; display: flex;
  justify-content: space-between; opacity: .85; }
"""


def impact() -> dict[str, dict[str, str]]:
    path = config.OUT / "impact.csv"
    if not path.exists():
        sys.exit("Run `make impact` first.")
    with path.open(encoding="utf-8") as file:
        return {row["Scenario"]: row for row in csv.DictReader(file)}


def slides(card: str) -> list[tuple[str, str]]:
    rows = impact()
    base, low = rows["Baseline (machine off)"], rows["Pessimistic"]
    mid, high, tier_b = rows["Expected"], rows["Optimistic"], rows["Expected, with Tier B"]
    lift, weeks10, weeks50 = ("Seat lift, same couples on vs off (points)", "Weeks to prove (10% holdout)",
                              "Weeks to prove (50% holdout)")
    whole = "Whole couples (8 weeks)"
    cost, extra_cost = "Cost per whole couple (Rs)", "Cost per extra whole couple (Rs)"
    world, costs = assumptions()["world"], assumptions()["costs"]
    ranked = sorted(world["seat_rate_by_source"].items(), key=lambda kv: -kv[1])
    channels = "".join(
        f"<tr><td>{NAMES[s]}</td><td>{world['source_mix'][s]:.0%}</td><td>{rate:.0%}</td>"
        f"<td>{100 * world['signup_to_place'] * rate * world['week2_both_back']:.0f}</td></tr>"
        for s, rate in ranked)
    scenario_rows = "".join(
        f"<tr{' class=hi' if r is mid else ''}><td>{name}</td><td>{r['Seat rate']}</td><td>{r[whole]}</td>"
        f"<td>{r['Plus couples']}</td><td>{r[lift]}</td></tr>"
        for name, r in (("Machine off", base), ("Pessimistic", low), ("<b>Expected (v1)</b>", mid),
                        ("Optimistic", high), ("Expected, sent on time (Tier B)", tier_b)))
    return [
        ("night", f"""<div class=cols style="grid-template-columns: 1.15fr 1fr; align-items: center; height: 590px">
<div><h1 style="font-size: 58px">A room with one empty seat is a lonely room.</h1>
<p>Of 1,464 rooms built, 840 (57%) had no second person within 7 days. That's <b>two leaks</b>, and each needs a
different fix:</p>
<ul><li><b>1a. Never shared.</b> The invite was never sent, so help them send it. We assume this is 35% of them.</li>
<li><b>1b. Shared, but not joined.</b> Show their person what's inside, or start with a movie night. We assume
65%.</li></ul>
<p style="margin-top: 18px">So we went deepest on <b>Seat</b>. The cheapest new couple is one you almost had.</p></div>
<img src="{card}" style="border: 0"></div>"""),
        ("", f"""<h1>Count couples, not users</h1><div class=cols>
<table><tr><th>Source</th><th>Share of sign-ups</th><th>Second seat</th><th>Whole couples per 100 sign-ups*</th></tr>
{channels}</table>
<div><div class=box><p><b>Our main number: whole couples a week.</b> Both seats are filled within 7 days, and both
partners come back in week 2.</p><p style="margin: 0"><b>Our day-3 signal:</b> the share of seats filled within
72 hours.</p></div>
<div class=note>Search brings the most sign-ups. <b>Word of mouth brings the most whole couples per sign-up.</b>
Each week, the machine suggests how to split the founder's 60 Find minutes. It allows for small samples, so a
lucky few couples can't decide it.</div></div></div>
<p style="font-size: 17px; margin-top: 22px">*Our estimate: the case's second-seat rate for each source, times its
overall sign-up-to-room (74%) and week-2 (44%) rates, which it doesn't split by source.</p>"""),
        ("", f"""<div class=cols style="grid-template-columns: 1.25fr 1fr"><div>
<h1>Never message the partner. Equip the inviter.</h1>
<p>Until they join, the partner isn't a user and hasn't agreed to anything. So every Seat nudge goes to the person
who built the room. It comes with:</p>
<ul><li>a message to send in their own chat</li>
<li>a <b>room card</b>: their character next to an empty, glowing seat</li>
<li>the couple's own invite link, tagged with a draft ID and no personal data</li></ul>
<p style="margin-top: 14px"><b>Second way in:</b> after a day, we suggest a watch party, which works before
their person has joined.</p>
<div class=note>A test checks <b>1,000 random couples</b> at 8 moments each. No message was ever aimed at a partner
who hadn't joined.</div></div><img src="{card}" style="border: 0"></div>"""),
        ("", """<h1>The whole funnel</h1><table class=small>
<tr><th>Stage</th><th>What triggers it</th><th>What goes out</th><th>Who sends it</th><th>Number to watch</th></tr>
<tr><td><b>Find</b></td><td>Public posts (Bluesky, or pasted in), seasonal dates, search gaps</td>
<td>Helpful replies that say who's behind them, 3 posts a week, page briefs</td><td>AI drafts; the founder edits
and posts by hand</td><td>Whole couples per founder hour</td></tr>
<tr class=hi><td><b>Seat</b> (deepest)</td><td>Not shared after 2 hours. Shared but not joined after 6, 24 and
72 hours. Days 1, 2, 3, 5 and 7 together</td><td>Message and room card, watch-party idea, first-week plan that
skips what they've done</td><td>AI drafts, founder approves, machine sends on time</td>
<td>72-hour seat rate (nudged vs holdout), week-2 return</td></tr>
<tr><td><b>Keep and grow</b></td><td>A free limit reached while both are active. Indian Plus ending within 5 days.
A quiet week. A 14-day streak, or 3 movie nights in a week</td><td>Plus offer, renewal reminder, one gentle hello,
an invite for another couple</td><td>AI drafts, founder approves, machine sends on time</td>
<td>Plus per 100 week-2 couples, renewals, seat rate of referred rooms</td></tr></table>
<div class=note><b>Easy to miss:</b> Plus bought in India never renews by itself. Without a reminder, couples can
lose it simply because nobody remembered.</div>"""),
        ("", """<h1>The machine</h1><div class=flow>
<div class=box><b>1. Events</b>The case's format. Duplicates and late events are handled.</div>
<div class=box><b>2. Couple state</b>Rebuilt from events, so order doesn't matter.</div>
<div class=box><b>3. Rules</b>Joined? Consent? Time zones? Limits? Holdout? Already done?</div>
<div class=box><b>4. Draft</b>AI writes, the guard checks, and names are added locally.</div>
<div class=box><b>5. Founder</b>Approves, edits or rejects.</div>
<div class=box><b>6. Send</b>Every rule is checked again first.</div></div>
<div class="cols three"><div class=box><b>AI only where it helps</b><p style="margin: 8px 0 0">It writes and judges
copy, and scores public posts. Code decides who gets a message and when.</p></div>
<div class=box><b>When things go wrong</b><p style="margin: 8px 0 0">A bad draft is rewritten up to twice. After
that, or if the AI is down, a labelled, hand-written template is used.</p></div>
<div class=box><b>Costs don't grow per couple</b><p style="margin: 8px 0 0">Copy is written per moment and group,
then reused. Couples' personal data stays out of message prompts.</p></div></div>
<div class=note><b>Tested:</b> clean and messy data gave the same key results for all 1,473 rooms. The full demo
also ran with internet access blocked and the AI switched off.</div>"""),
        ("", """<div class=cols style="grid-template-columns: 1fr 1.05fr"><div><h1>Seat, running live</h1>
<p><b>Right:</b> Aanya's 6-hour nudge. The guard rejected the bad first draft (a planned failure), and the
rewrite passed.</p>
<p><b>Below:</b> Delhi and Toronto. The message was due around 03:10 in Delhi, so it waited until
<b>19:30 in Delhi and 09:00 in Toronto</b>.</p>
<img src="img/deferral.png" style="height: 205px; width: 100%; object-fit: cover; object-position: top">
<ul style="margin-top: 16px"><li><b>No consent:</b> an in-app card instead of an email</li>
<li><b>Partner joins first:</b> the waiting draft is cancelled</li></ul></div>
<img src="img/queue.png" style="height: 600px; width: 100%; object-fit: cover; object-position: bottom"></div>"""),
        ("", """<h1>Find and Keep, running</h1><div class=cols><div>
<img src="img/find.png" style="height: 335px; width: 100%; object-fit: cover; object-position: top">
<p style="margin-top: 16px"><b>Find helps first</b>, and says who built Soultied. Of 32 invented test posts, the 11
with risk flags (such as a possible minor, distress or abuse) got <b>no reply draft</b>.</p></div>
<div><img src="img/gaps.png" style="height: 160px; width: 100%; object-fit: cover; object-position: 0 50%">
<p style="margin: 10px 0 10px; font-size: 20px"><b>Soultied already has watch-party pages</b>, so we look for what they miss
(made-up search data).</p>
<div class="box tight"><b>Keep: the right moment, or nothing</b><ul style="margin-top: 6px">
<li>Fourth movie night: a Plus offer to both partners, in their own currency</li>
<li>Already on Plus: the offer is <b>held back</b>, and the reason is logged</li>
<li>Plus ending in India: only the person who paid is reminded</li></ul></div></div></div>"""),
        ("", f"""<h1>About {float(mid['Plus couples']) - float(base['Plus couples']):.0f} more Plus couples in 8 weeks (simulated)</h1>
<div class=cols style="grid-template-columns: 1.3fr 1fr"><div><table class=small>
<tr><th>Scenario</th><th>Second seat</th><th>Whole couples</th><th>Plus couples</th><th>Seat lift (points)</th></tr>
{scenario_rows}</table>
<p style="font-size: 17px; margin-top: 18px">Average of {assumptions()['response']['replications']} simulated
8-week runs, with the same couples in every scenario. The main assumption is that each nudge multiplies the chance of
sharing (S0) or joining (S1 to S3) by 1.2 to 1.6 for 24 hours. The 8-week baseline must match the case within 3
points, or nothing runs. Not modelled: the daily message limit, and approval delays outside Seat.</p></div>
<div><div class=box><div class=big>2x</div><p style="margin: 0">Approving only once a day <b>halves the Seat lift</b>.
Sending on time nearly doubles it, from {mid[lift]} to {tier_b[lift]} points.</p></div>
<div class=note><b>Proving it takes time.</b> A random 10% of couples get no Seat nudges, so we can compare them
fairly. But proving the v1 lift that way would take about {mid[weeks10]} weeks. With Tier B and a 50% holdout, it
takes about {tier_b[weeks50]}. Use 50% to learn, then 10% to keep watch.</div></div></div>"""),
        ("", f"""<h1>2.5 founder hours a week, well under budget</h1><div class="cols three">
<div class=box><div class=big>2.5 h</div><p>a week (our target)</p><ul><li>Approving: 10 min a day, in batches</li>
<li>Find: 60 min</li><li>Content calendar: 20 min</li></ul></div>
<div class=box><div class=big>Rs 1,250</div><p>a month, or up to Rs 1,950 in month 1. The cap is Rs 4,000.</p>
<ul><li>AI: about Rs 150, plus up to Rs 700 in month 1</li><li>Email: under Rs 100</li>
<li>Server: up to Rs 1,000 (an allowance)</li></ul></div>
<div class=box><div class=big>Rs {mid[extra_cost]}</div><p>per <b>extra</b> whole couple (Rs {mid[cost]} across all
of them). This uses Rs {costs['tools_rupees_per_month']:,} a month for tools and
Rs {costs['founder_rupees_per_hour']} an hour for the founder's time.</p></div></div>
<div class=note><b>What breaks first at 10x:</b> (1) The approval queue, at about 1,300 moments a day. The fix is
Tier B, where approved templates send automatically. (2) Email delivery. (3) The database. (4) Bluesky's rate
limits. AI cost isn't on this list, because copy is reused.</div>"""),
        ("night", """<h1>What we chose not to do, and the risks</h1><div class=cols>
<div class=box><b>We chose not to</b><ul style="margin-top: 10px">
<li><b>Use Reddit's API or scrape it.</b> Commercial use needs a contract, so the founder pastes in posts</li>
<li><b>Contact a partner</b> who hasn't joined</li><li><b>Post anything automatically</b></li>
<li><b>Invent</b> reviews or "real couples"</li><li><b>Treat a yes to email as a yes to offers</b></li></ul>
<p style="margin: 14px 0 0">We support consent by purpose, instant withdrawal and deletion now. Most duties under
India's DPDP Rules start in May 2027.</p></div>
<div class=box><b>Risks</b><ul style="margin-top: 10px">
<li><b>The results are simulated.</b> We show a range, list our assumptions and use a holdout</li>
<li><b>Nudges could annoy people.</b> At most 3 Seat nudges per couple, ever. If withdrawals rise, we stop</li>
<li><b>Not tested live yet:</b> AI models, Bluesky and real email. The demo doesn't need them</li>
<li><b>Name removal in public posts isn't perfect.</b> The founder sees what's kept</li></ul>
<p style="margin: 14px 0 0"><b>We'd ask Soultied for:</b> the room card in invite previews, an invite link in events,
consent by purpose, and Plus end dates.</p></div></div>"""),
    ]


def build() -> Path:
    chrome = CHROME if Path(CHROME).exists() else shutil.which("google-chrome") or shutil.which("chromium")
    if not chrome:
        sys.exit("The deck needs Google Chrome or Chromium to make the PDF.")
    missing = [n for n in ("queue", "deferral", "find", "gaps") if not (DOCS / "img" / f"{n}.png").exists()]
    if missing:
        sys.exit(f"Missing screenshots in docs/img: {', '.join(missing)}")
    card = render_card("Aanya", 0, DOCS / "img", "card")[0]
    css = CSS % ({"font": (ROOT / brand()["font"]).as_uri()} | brand()["palette"])
    pages = slides(f"img/{card.name}")
    body = "".join(
        f'<section class="{kind}">{html}<footer><span>{FOOT}</span><span>{i} / {len(pages)}</span></footer></section>'
        for i, (kind, html) in enumerate(pages, start=1))
    source = DOCS / "deck.html"
    source.write_text(f"<!doctype html><html lang=en><meta charset=utf-8><title>Two seats, one room</title>"
                      f"<style>{css}</style><body>{body}</body></html>", encoding="utf-8")
    target = DOCS / "deck.pdf"
    subprocess.run([chrome, "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
                    "--allow-file-access-from-files", f"--print-to-pdf={target}", source.as_uri()],
                   check=True, capture_output=True, timeout=120)
    source.unlink()
    return target


if __name__ == "__main__":
    print(f"Wrote {build()}")
