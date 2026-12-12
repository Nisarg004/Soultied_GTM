# Soultied GTM machine

*Two seats, one room.* An AI-assisted go-to-market machine for [Soultied](https://soultied.app) that **wins couples, not users**: it finds the moments a couple needs help, drafts the message in Soultied's voice, and waits for a person to approve. Built for the Case Union 4.0 AI & Analytics case.

> **All couples and results here are simulated** and calibrated to the case appendix (page 13). Aanya, Rohan and every other named couple are fictional. A pre-written stand-in writes the drafts, not a live AI model.

## For judges: start here

| Submission item | Where it is |
|---|---|
| Deck (10 slides) | [docs/deck.pdf](docs/deck.pdf) |
| One-page run sheet (what runs when, what a person approves, hours, cost, what breaks at 10x) | [docs/run_sheet.pdf](docs/run_sheet.pdf), source [RUN_SHEET.md](RUN_SHEET.md) |
| Demo video (screen-recorded, under 5 minutes) | linked in the Unstop submission; script in [docs/VIDEO_SCRIPT.md](https://drive.google.com/drive/folders/1Nnym4m3uU5jwJbeaWYF9EabsAFTGO32L) |
| The automation (this repo) | run it in 3 commands below; `make demo` or `python -m scripts.demo` |

**The problem we chose.** In the case's data, 57% of rooms never get their second person (840 of 1,464). Most of those invites were sent; the partner just never came in. So we went deepest on **Seat**, on *both* sides of the invite: we help the person who sent it, and we redesign the page their person lands on.

**Where to look for each judging criterion**

| Criterion | What to look at |
|---|---|
| It actually works (25%) | `python -m scripts.demo` runs the whole thing offline. 298 tests (`python -m pytest`). It shows failures on purpose: a planned bad AI draft the guard blocks, the AI being down (templates take over), duplicate/late/incomplete events. |
| Funnel thinking (25%) | Funnel map: deck slide 4. Numbers to watch and impact estimate with stated assumptions: deck slides 7 to 8, [config/assumptions.yaml](config/assumptions.yaml). Hypothesis check on the case's hint: [PLAN_V2.md](PLAN_V2.md). |
| Sounds and looks like Soultied (20%) | Message templates in `gtm/templates/`, brand rules in `config/brand.yaml` (palette, banned phrases, glossary), the room card (`gtm/render/room_card.py`), the partner page (`doorway/`). All checked by the brand guard (`gtm/guard.py`). |
| Cost, effort and scale (15%) | About Rs 1,250 a month (cap Rs 4,000), 2.75 founder hours a week (a target), and what breaks first at 10x: [RUN_SHEET.md](RUN_SHEET.md). |
| Responsible by design (15%) | Consent per person, channel and purpose (`gtm/consent.py`); a person approves every message and every public post; the partner who hasn't joined is never contacted; withdrawal and deletion endpoints; no Reddit automation. See "Hard rules" in [CLAUDE.md](CLAUDE.md). |

**The funnel, in one table** (full version: deck slide 4)

| Stage | Trigger | What goes out | Who sends | Number to watch | Built here |
|---|---|---|---|---|---|
| Find | public posts (pasted or Bluesky), seasonal dates, search gaps | helpful reply drafts, 3 posts a week, page briefs | AI drafts, founder posts by hand | whole couples per founder hour | `find/` |
| Seat (deepest) | room built, invite not shared / shared but not joined; partner opens the invite | message and room card for the inviter, watch-party idea, first-week plan, **the partner's page** | AI drafts, founder approves | 72-hour seat rate, partners joined in 72h (page A vs C) | `gtm/`, `doorway/` |
| Keep and grow | free limit hit while both are active, Plus ending in India, quiet week, streak | Plus offer, renewal reminder, one gentle hello, invite another couple | AI drafts, founder approves | Plus per 100 week-2 couples, renewals | `gtm/triggers.py`, `gtm/keep.py` |

**Simulated results** (`out/impact.csv`, average of 40 seeded 8-week runs, same couples in every row):

| Scenario | Second seat | Whole couples | Plus couples |
|---|---|---|---|
| Machine off | 42.4% | 272 | 20.0 |
| Nudges only | 45.2% | 333 | 27.4 |
| Nudges + partner page C | 48.7% | 356 | 29.2 |

**What we did not do, and what we have not tested.** Live AI models, Bluesky and real email have not been tested (the demo runs offline on a mock). Automatic sending ("Tier B") is simulated, not built. The partner page's effect is an assumption (no public benchmark exists), which is why it ships as an A/B test with a rollback alarm. We never use Reddit's API, never post automatically, and never contact a partner who has not joined.

## How the code is organised

```
sim/ (synthetic couples, calibrated to the case)  -->  POST /events (gtm/api.py)
  -->  couple state (gtm/state.py, a pure fold over events)
  -->  triggers (gtm/triggers.py)  -->  policy: consent, time zones, caps, holdout (gtm/policy.py)
  -->  message factory + brand guard (gtm/factory.py, gtm/guard.py)  -->  founder approves (console/)
  -->  mock outbox (gtm/outbox.py)

find/      Stage 1: scoring public posts, reply drafts, content calendar, channel allocator (drafts only)
doorway/   The partner's invite page (A today / B plan / C peek and plan) and the link-preview card
gtm/brief.py, gtm/experiment.py   Founder's Monday brief, and the A/B readout with a rollback alarm
console/   The founder's screens: Brief, Queue, Find, Dashboard, Audit, Doorway
config/    Settings, labelled assumptions, brand rules, seasonal dates   tests/   298 tests
```

Read [PROGRESS.md](PROGRESS.md) for what was built, every ruling that departs from the plan, test output and known limits. Read [PLAN_V2.md](PLAN_V2.md) for the research behind the partner page and the A/B test.

**Quick start** (Python 3.11+; installing packages needs the internet, everything else runs offline):

```powershell
python -m venv .venv ; .venv\Scripts\python -m pip install -r requirements.txt
$env:CHAOS_BAD_DRAFT=1; .venv\Scripts\python -m scripts.demo     # opens the console at http://127.0.0.1:8501/Queue
```

In the demo, simulated time pauses whenever a demo couple needs you. Click an empty part of the page and press **A** to approve, **X** to reject. Then open the **Doorway**, **Dashboard** and **Brief** pages. macOS/Linux: `make setup && make test && CHAOS_BAD_DRAFT=1 make demo`.

---

## What makes it different

Most machines for this case nudge the person who built the room. Ours does that too, and then works on the other side of the invite, where the case's own numbers say most couples are lost.

1. **The partner's doorway** (`doorway/`, console page **Doorway**). Today a partner who taps an invite lands on a sign-in wall: no name, no room, no plan. We built the page they should see instead. It says who invited them, shows the room, and proposes a first night converted to *their* time zone by their own browser, so we never learn where they are. It also builds a 1200 × 630 link card for chat previews. Page A is today's page, kept word for word as the control. We never message the partner.
2. **A test that tells the truth** (`gtm/experiment.py`, `sim/doorway_experiment.py`, Dashboard). No public benchmark says how much a better invite page helps, so it ships as an A/B test with a weekly readout: *ship*, *drop*, *keep testing* or *not enough*, plus a rollback alarm. We simulated the test itself at Soultied's traffic. It shows that a small gain can't be proven in 8 weeks, and the plan is built around that: ship page C to 80% of invites and keep a 20% control.
3. **The founder's Monday brief** (`gtm/brief.py`, console page **Brief**, `make brief`). A dashboard shows numbers. The brief says what to do in 15 minutes. It puts the biggest leak first, says where to spend the Find hour and what to ask Soultied's developers for, and starts with **Stop** if withdrawals, costs or the queue go over their limits. It holds no names, emails or user IDs.

In the simulation, nudges alone take rooms with a second person from 42.4% to 45.2%, and nudges plus page C take them to 48.7% (`out/impact.csv`). The page's effect is a stated, modest assumption (`config/assumptions.yaml`). See [PLAN_V2.md](PLAN_V2.md) for the research behind these choices.

## Set up (about 10 minutes)

You need Python 3.11 or newer. Installing packages needs the internet; after that, everything runs offline.

**Windows (PowerShell).** Put the folder somewhere with a short path, such as `C:\soultied`, because some packages have very long file names.

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python -m pytest
$env:CHAOS_BAD_DRAFT=1; .venv\Scripts\python -m scripts.demo
```

**macOS or Linux.**

```bash
make setup
make test
CHAOS_BAD_DRAFT=1 make demo
```

`python -m scripts.demo` works on every system and does the same as `make demo`.

The demo opens the queue in your browser and replays events at 1 simulated hour per second. **Time pauses whenever a demo couple needs you.** Press **A** to approve, **X** to reject, and Ctrl+C in the terminal to stop.

The first run takes about 20 seconds longer, because it also runs the impact simulation. The demo uses its own database (`data/demo.db`), so it never touches real data or sends real email.

| To show | Run |
|---|---|
| The guard rejecting a bad draft | `CHAOS_BAD_DRAFT=1 make demo` |
| The AI being down, with labelled templates used instead | `LLM_DOWN=1 make demo` |
| Duplicate, late and incomplete events | Always on in the demo |
| A slower replay | `SPEED=1200 make demo` |
| Data that matches the case appendix | `make calibrate` |
| The impact table and charts | `make impact` (writes to `out/`) |
| The partner pages and the A/B test simulation | `make doorway` (writes `out/doorways/` and `out/doorway.json`) |
| The founder's Monday brief | `make brief` (writes `out/monday_brief.html` and `.md`) |
| The deck and the one-page run sheet | `python -m scripts.build_deck` and `python -m scripts.build_run_sheet` (need Chrome or Edge) |

## How it works

```
events -> couple state -> triggers -> policy rules -> message + brand guard -> you approve -> outbox
```

- **Never contacts someone who hasn't joined.** Before that, every message goes to the partner who built the room, with a message and room card to share. A test checks this on 1,000 random couples.
- **Checks consent for each person, channel and purpose.** Without consent, the message becomes an in-app card.
- **Respects both time zones.** Nothing goes out between 22:00 and 09:00, and messages to both partners wait for a time that suits both.
- **Knows when to stop.** It sends at most 1 message a day to each person, and 3 Seat nudges per couple, ever.
- **Keeps a 10% holdout** that gets no Seat nudges, so the lift can be measured fairly.
- **Keeps personal data out of AI prompts for messages.** Names and prices are filled in on your computer. Because copy is reused across couples, AI costs don't grow with each new couple.
- **Checks the rules again before sending.** If the partner joined while a draft was waiting, the draft is cancelled.

Find works with any post you paste in, or with Bluesky's official API. **It never opens Reddit and it can't post anywhere.** Public posts are cleaned of contact details, handles and likely names before the AI reads them, but that can't catch every name.

## Use it with real couples

1. **Set up your settings.** Run `cp .env.example .env`. Set `INGEST_TOKEN` to a long random value before anything outside your computer can reach the API, and put HTTPS in front of it. **The console has no login, so keep it on your own computer.**
2. **Start it.** Run `make api` in one terminal and `make console` in another.
3. **Mark the start.** Run this once, before you send any events, so the lift only counts couples from here on:
   ```bash
   curl -X POST localhost:8000/machine/start -H "Authorization: Bearer $INGEST_TOKEN"
   ```
4. **Send events.** Soultied posts the same JSON as on case page 11, one event or a list, to `POST /events`. Sending one twice is safe.
5. **Add names (optional).** Send `{"name": "...", "email": "...", "colourway": 0}` to `PUT /profiles/{user_id}`. Colourways run from 0 to 7.
6. **Scan every hour.** Add this to cron: `0 * * * * cd /path/to/repo && make tick`
7. **Show in-app cards.** When someone visits, Soultied shows what `GET /cards/{user_id}` returns.

These optional `meta` fields make it work better. We recommend Soultied adds them:

| Field | On | Why it matters |
|---|---|---|
| `invite_url` | `place_created`, `invite_shared` | Puts the couple's own invite link in the message. Without it, the message asks them to paste it in. Only `https://soultied.app` links are accepted. |
| `consent_purposes` | any event | A list that can include `couple_updates` and `offers`. Without it, agreeing to email covers updates but **not** offers, which become in-app cards. |
| `expires_at` | `plus_started` | Needed for accurate renewal reminders in India. |
| `limit`, `service`, `plan` | `limit_reached`, `movie_night`, `plus_started` | Makes messages more specific. |

For referred couples, set `source` to `referral` when they arrive from a link with `src=referral`.

### Use a real AI model

Set `LLM_PROVIDER=anthropic` and `ANTHROPIC_API_KEY` in `.env`. Claude Opus 5.5 writes the copy and Claude Haiku 5.5 judges it. If Opus refuses a request, the API can retry it with a fallback model. You can change the models in `config/settings.yaml`.

Gemini also works, but only with `GEMINI_PAID_TIER=1`, because Google may use free-tier prompts to improve its products. **Neither provider has been tested live here yet**, so approve the first drafts one at a time.

### Send real email (test inboxes only)

Set the `SMTP_*` values and list your test addresses in `TEST_INBOX_ALLOWLIST`. **Only listed addresses can ever get real email**; everything else stays in the mock outbox. Going live with customers means changing that rule in the code on purpose, after setting up a sending domain with SPF, DKIM and DMARC, and a working page at `soultied.app/consent/withdraw`. That page doesn't exist yet. It must confirm who the user is before calling the endpoint below.

### Withdraw consent or delete someone

```bash
curl -X POST localhost:8000/consent/withdraw -H "Authorization: Bearer $INGEST_TOKEN" \
  -H "Content-Type: application/json" -d '{"user_id": "usr_123"}'
curl -X DELETE localhost:8000/users/usr_123 -H "Authorization: Bearer $INGEST_TOKEN"
```

- **Withdrawing consent** takes effect straight away and cancels waiting emails. Only a new opt-in from that person, recorded as theirs, can undo it. A later event can't. Add `"purpose": "offers"` to stop only offers.
- **Deleting someone** removes their events, consent records, profile, messages, cards and log entries. It also closes their rooms, because their partner's messages name them. A one-way hash of their user ID stays, so late events can't bring them back. **Delete your own backups too.**

## Where things are

| Folder | What's in it |
|---|---|
| `gtm/` | The engine: state, triggers, policy, messages, guard, API, the A/B readout and the Monday brief |
| `doorway/` | The partner's invite pages (A, B, C) and the link card |
| `find/` | Post scoring, reply drafts, content calendar, page gaps, channel allocator |
| `console/` | The founder's screens: queue, Find, dashboard, audit, doorway, brief |
| `sim/` | Simulated couples, calibration and the impact experiment |
| `config/` | Policy settings, **labelled assumptions**, brand rules, seasonal dates |

See [RUN_SHEET.md](RUN_SHEET.md) for the weekly routine, costs and what breaks first. See [PROGRESS.md](PROGRESS.md) for test results, known limits and every place the build differs from the plan. `make export` creates a zip without secrets, databases or generated files.

The Pixelify Sans font is under the SIL Open Font License ([assets/OFL.txt](assets/OFL.txt)).
