# Soultied GTM Machine: Execution Plan

> Execution spec for Claude Code. Build phases in order. Each phase lists its goal, files, spec and **Done when** checks. Do not start a phase until the previous phase's checks pass. Keep `CLAUDE.md` at the repo root (provided alongside this file).

**Deadline:** 2 Dec 2026, 12:00 PM IST. Freeze code by **2 Dec, 06:00 IST**.

---

## 0. What we verified, and what it changes

| # | Fact checked (30 Nov–1 Dec 2026) | Consequence for the build |
|---|---|---|
| V1 | The case PDF's starter-pack link was never filled in ("[starter-pack link to fill]"). The PDF has no attachments or links to data. The Unstop page has no data files. | All user data is **synthetic**, calibrated to the PDF appendix (page 13). State this on the first slide of the demo. |
| V2 | Reddit's official Data API is approval-gated; commercial use needs a contract; new public access requests reportedly stop on 31 Oct 2026. Sources: redditinc.com/policies/data-api-terms, bigideasdb.com/how-to-get-reddit-api-key, apiserpent.com/blog/free-reddit-api | **No automated Reddit ingestion.** Most teams will propose a "Reddit API listener"; for a commercial startup in Dec 2026 that is a compliance problem. We build a **clipper** (the founder pastes posts they read) plus a **Bluesky adapter**, Bluesky having an open, official public API. Name this choice explicitly in the deck. |
| V3 | soultied.app already has one watch-party page per service (/watch/netflix/, /watch/prime-video/, /watch/jiohotstar/, ...). | "Build `<service> watch party` SEO pages" is **already done**. A generic plan repeats it. We instead build a **gap finder**: it mines Search Console queries (mocked) and drafts briefs only for missing long-tail pages (for example "watch JioHotstar together from Canada"). |
| V4 | The watch party works **without a Soultied place**; the host copies a link and the guest lands on the same show. Watch-party links show who started the party and what's playing. Sources: soultied.app/watch/, soultied.app/privacy/ | A partner who joined a watch party has **already sat on the couch**. This is a second, warmer route to the second seat ("watch first, move in later"). Seat stage nudge #2 uses it. |
| V5 | Soultied's privacy policy describes **no marketing emails or push notifications**, only sign-in email. The place stores both partners' **time zones**. An opt-in **couples board** exists (pixel characters, generated couple name, activity numbers only). | (a) Our machine needs a purpose-specific **consent ledger**; we never assume consent. (b) The two-time-zone gate uses data the product already has. (c) Social proof comes from the existing opt-in couples board, never invented testimonials. |
| V6 | India's DPDP Rules 2025 were notified 13–14 Nov 2025 with phased commencement: consent-manager rules from 13 Nov 2026, most data-fiduciary obligations from 13 May 2027. | Build to the **May 2027 standard now**: notice, purpose-specific consent, easy withdrawal, minimal data, deletion. This is a "responsible by design" point no one else will have dated correctly. |
| V7 | Gemini 2.5 models were shut down on 16 Oct 2026. Free-tier Gemini data may be used to improve Google's products, and free-tier limits are low and change often. | (a) A provider abstraction with a **mock provider** for offline and deterministic runs. (b) **Never send user data to a free tier that trains on it.** (c) Generate copy per **segment × moment** (cached), not per user, so LLM cost doesn't grow with users. Confirm model IDs and prices at build time. |
| V8 | Indian Plus is bought with a code via Razorpay and **does not auto-renew** (case page 4). | Indian Plus couples churn **by default** at expiry. A renewal-moment automation is a free retention lever that most teams will miss. |

---

## 1. Strategy, refined

### 1.1 The unit of everything is the couple
All metrics are per **place**, not per user:
- **North star:** *Whole Couples per Week (WCW)*, meaning places with both seats filled and both active in week 2.
- **Leading indicator (day 3, not day 70):** **72-hour seat rate**.
- **Revenue metric:** Plus couples per 100 week-2 couples.
- **Find metric:** whole couples per founder-hour, by channel (not sign-ups).

### 1.2 Where couples are lost (from the appendix)
1,464 places built → 624 seated (42.6%) → 274 both back in week 2 (43.9%) → 20 Plus (7.3%).

Leak 1 is really **two different leaks**, and the event schema can tell them apart:
- **1a, never shared:** `place_created` with no `invite_shared`. The fix is the inviter's own motivation and a ready-made share kit.
- **1b, shared but not joined:** `invite_shared` with no `partner_joined`. The fix is what the partner sees, a better hook, and a second route (the watch party).

The machine treats them as separate states with separate messages. This is the single most important modelling choice.

### 1.3 Core principle: never message the partner, equip the inviter
Before `partner_joined`, the partner is **not a user** and gave no consent. Every Seat nudge goes to the inviter, who chose Soultied, and carries a personal **share kit**:
- a WhatsApp-ready text,
- a generated **room card** PNG: their pixel room, the inviter's character on the couch, an empty seat, and the line "Your seat is waiting",
- a link tagged with `draft_id`, for attribution.

Love does the distribution; Soultied stays clean.

### 1.4 Channel truth: rank sources by whole couples
Sign-up share vs second-seat rate from the appendix:

| Source | Sign-ups | Seat rate |
|---|---|---|
| Search | 28% | 38% |
| Instagram | 21% | 41% |
| Word of mouth | 20% | 55% |
| Reddit | 17% | 49% |
| Product Hunt | 14% | 27% |

The machine's **channel allocator** ranks sources by expected whole couples per founder-hour, using a Beta posterior on seat rate so small samples don't fool it. That decides where the founder's Find minutes go each week.

### 1.5 Measure lift honestly
A deterministic **10% holdout** (`hash(place_id) % 10 == 0`) receives no Seat nudges. The dashboard reports **incremental** seat rate (treated minus holdout), not raw before/after. On synthetic data the lift comes from stated assumptions; the *method* is the deliverable.

---

## 2. Architecture

```
            ┌────────────── Synthetic world (seeded) ──────────────┐
            │ generator → events.jsonl (+ chaos: dupes, out-of-order,│
            │ missing tz) + demo_couples.json                        │
            └───────────────┬───────────────────────────────────────┘
                            │ POST /events  (same contract Soultied would call)
                    ┌───────▼────────┐
                    │ Ingest (FastAPI)│ idempotent by hash, reorders by `at`
                    └───────┬────────┘
                    ┌───────▼────────┐
                    │ Couple state    │ NEW→BUILT→SHARED→SEATED→WEEK2→PLUS
                    │ machine (SQLite)│ + QUIET, CHURN_RISK
                    └───────┬────────┘
                ┌───────────▼───────────┐
                │ Policy engine          │ consent ledger · two-tz quiet hours
                │                        │ · frequency cap · holdout · suppression
                └───────────┬───────────┘
                ┌───────────▼───────────┐
                │ Message factory        │ segment×moment brief → LLM writer
                │                        │ → brand guard (lint + judge) → regen ≤2
                │                        │ → fallback template · room-card renderer
                └───────────┬───────────┘
                ┌───────────▼───────────┐
                │ Founder console        │ approval queue (batch approve, edit,
                │ (Streamlit)            │ reject + reason), audit log, dashboard
                └───────────┬───────────┘
                    ┌───────▼────────┐
                    │ Outbox          │ mock send (default) · real email to
                    │                 │ allow-listed test inboxes only
                    └────────────────┘
 Stage 1 side-branch: Bluesky adapter + clipper → intent scorer → reply drafts
 / content calendar / page briefs → founder approves → founder posts by hand
```

**Stack:**
- Python 3.11
- FastAPI and uvicorn
- SQLite (stdlib `sqlite3`)
- pydantic v2
- Streamlit
- Pillow
- httpx
- PyYAML
- pytest

LLM: provider interface with `mock` (default, deterministic), `anthropic`, and `gemini` (paid tier only). No Docker is required.

---

## 3. Phases

The time boxes assume Claude Code executes them and a human reviews between phases. Total is about 22 hours of build, leaving buffer for the deck and video.

### Phase 0: Scaffold and contracts (≈1h)
**Goal:** the skeleton, configuration and the single source of truth for event shapes.

Files:
```
soultied-gtm/
  CLAUDE.md  README.md  requirements.txt  .env.example  Makefile
  config/settings.yaml        # quiet hours, caps, holdout %, prices, model ids
  config/assumptions.yaml     # every simulated behavioural parameter, each labelled ASSUMPTION
  config/brand.yaml           # palette, banned phrases, glossary, voice examples
  gtm/schema.py               # pydantic Event, Consent, enums
  gtm/clock.py                # SimClock (speed factor) + RealClock
  gtm/db.py                   # SQLite init + migrations
  gtm/llm/base.py  gtm/llm/mock.py  gtm/llm/anthropic.py  gtm/llm/gemini.py
  tests/
```

Spec:
- `Event` matches the case exactly: `event, at, place_id, user_id, country, timezone, source, channel, consent{email,push}`. Add **only** an optional `meta: dict` for details (for example `{"limit":"movie_nights"}`, `{"service":"netflix"}`, `{"plan":"yearly","expires_at":...}`). Unknown event names are rejected with a logged reason, not a crash.
- Event enum: `signed_up, place_created, invite_shared, partner_joined, letter_opened, movie_night, limit_reached, plus_started, went_quiet`.
- `brand.yaml` holds:
  - the palette hex values from case page 11,
  - banned phrases (at minimum: "revolutionise", "revolutionize", "unlock", "premium engagement", "game-changer", "soulmate guaranteed", any service logo reference),
  - a glossary that must be explained on first use (stitches, After dark, the fire, place, Plus),
  - approved voice examples from page 11.
- `make setup`, `make test` and `make demo` exist; they can be stubs for now.

**Done when:** `make setup && make test` passes; `python -c "from gtm.schema import Event"` works; validating the case's example event from page 11 succeeds.

### Phase 1: Synthetic world (≈2.5h)
**Goal:** realistic, seeded data whose baseline reproduces the appendix, plus hand-built demo couples and deliberate data problems.

Files: `sim/generate.py`, `sim/demo_couples.json`, `sim/calibrate.py`, `tests/test_calibration.py`

Spec:
- **Volume:** places built per week = `[140,152,300,175,161,168,190,178]`. Sign-ups ≈ places / 0.744.
- **Source mix and seat rates** as in section 1.4. **Split Leak 1:** of unseated places, ASSUMPTION 35% never shared (1a) and 65% shared but not joined (1b). Put this in `assumptions.yaml`.
- **Join timing:** log-normal hazard; median 9h after `invite_shared`; about 80% of eventual joins happen within 72h.
- **Week 2:** 43.9% of seated places produce `letter_opened` events from both users in days 8–14.
- **Plus:** 7.3% of week-2 couples get `plus_started` within 30 days, preceded by a `limit_reached` in 70% of cases (ASSUMPTION).
- **`went_quiet`:** emitted 7 days after the last activity for seated couples who stop.
- **Geography:**
  - Countries: IN 35%, US 20%, UK 10%, CA 8%, AU 6%, DE 5%, AE 5%, SG 4%, other 7% (ASSUMPTION; Global/English-first per case page 5).
  - 30% of couples are in different time zones; the partner's time zone is revealed only at `partner_joined`.
- **Consent:**
  - `email: true` for 70%, `push: true` for 40%.
  - Consent applies only to the user who signed up; partners get their own consent at join.
- **Diurnal realism:** event times follow a local-time activity curve (peaks 13:00 and 21:00 local).
- **Chaos mode** (`--chaos`): 2% duplicate events, 1% out-of-order by up to 2h, 0.5% missing timezone, 0.3% `partner_joined` with no prior `invite_shared`.
- **Demo couples** (fixed IDs, used in the video). Aanya and Rohan are explicitly labelled `fictional: true`.

| place_id | Scenario | Shows |
|---|---|---|
| `plc_aanya_rohan` | Shared, not joined → nudges → joins → week-1 plan | The Seat path |
| `plc_never_shared` | Place built, invite never shared | Leak 1a nudge |
| `plc_delhi_toronto` | Nudge due at 03:10 for the recipient | Quiet-hours deferral |
| `plc_no_consent` | `consent.email:false, push:false` | In-app card only, no email |
| `plc_movie_limit` | 4th movie night → `limit_reached` while both active | Plus offer |
| `plc_already_plus` | Plus active, hits a limit | **No** upsell (suppression) |
| `plc_quiet` | `went_quiet` | Win-back, max 1 |
| `plc_in_renewal` | India Plus code expiring in 5 days | Renewal reminder (V8) |
| `plc_holdout` | Hash lands in holdout | Logged "held out", no send |

`calibrate.py` prints the generated funnel next to the appendix and exits non-zero if any stage differs by more than ±3 percentage points.

**Done when:** `python -m sim.generate --seed 42 --weeks 8 --out data/events.jsonl` runs in under 10 seconds; `python -m sim.calibrate` passes; the test asserts determinism (same seed gives the same hash).

### Phase 2: Ingestion and the couple state machine (≈2h)
**Goal:** events in, correct per-couple state out, robust to messy data.

Files: `gtm/api.py`, `gtm/state.py`, `gtm/replay.py`, `tests/test_state.py`

Spec:
- `POST /events` accepts one event or a batch.
  - Idempotency key = sha256 of the canonical JSON.
  - Events are stored raw, then applied in `at` order per place. A late event triggers a recompute for that place.
- `PlaceState`: `place_id, stage, inviter_id, partner_id, inviter_tz, partner_tz, country, source, consent_by_user, created_at, shared_at, joined_at, last_active_by_user, plus_until, limits_hit[], nudges_sent[], holdout:bool`.
- Stages: `BUILT → SHARED → SEATED → ACTIVE_WEEK1 → WEEK2 → PLUS`, plus side states `QUIET` and `CHURN_RISK`. `partner_joined` without `invite_shared` is accepted, sets `SEATED`, and logs an anomaly.
- A missing timezone is inferred from the country's primary time zone and marked `tz_inferred=true`; inferred time zones use a stricter quiet window.
- `replay.py` streams `events.jsonl` into the API on the `SimClock`. At `--speed 3600`, one simulated hour passes per second.

**Done when:** replaying with `--chaos` gives the same final states as a clean replay (except the anomaly log); tests cover duplicates, out-of-order events, orphan joins and missing time zones.

### Phase 3: Policy engine (≈2h)
**Goal:** decide *whether, to whom, when and on which channel* a message may go. Separate this logic from content.

Files: `gtm/policy.py`, `gtm/consent.py`, `gtm/triggers.py`, `tests/test_policy.py`

Spec:
- **Triggers** (each a pure function `state, now → list[Intent]`):

| ID | Condition | Recipient | Stage |
|---|---|---|---|
| S0 | BUILT, no share after 2h | inviter | Seat (1a) |
| S1 | SHARED, no join after 6h | inviter | Seat (1b) |
| S2 | SHARED, no join after 24h; the hook is "start a watch party tonight, no place needed" (V4) | inviter | Seat (1b) |
| S3 | SHARED, no join after 72h; last nudge ("send it another way"), then **stop** | inviter | Seat (1b) |
| W1–W5 | Week-1 plan after `partner_joined`, day 1/2/3/5/7: first letter, first game, first movie night, fire at 4 days, week recap. **Adaptive:** skip a step the couple already did. | both | Seat |
| K1 | `limit_reached` and both users active ≥3 of the last 7 days and not Plus and no Plus offer in 14 days | both | Keep |
| K2 | India Plus `expires_at` within 5 days (renewal, V8) | payer | Keep |
| K3 | `went_quiet`; max one win-back per 30 days, tied to the couple's own state (pet, fire, last show) | both | Keep |
| K4 | Peak moment (fire ≥14, or 3rd movie night in 7 days): referral ask + couples-board opt-in | both | Grow |

- **Rules, applied in order.** Each rejection is logged with a reason code.
  1. **Never contact a non-user.** A `partner_id` must exist and have joined.
  2. **Consent per user and channel.** No consent means channel = `in_app`, shown as a card on next visit, **never** silently dropped.
  3. **Quiet hours** 22:00–09:00 in the recipient's time zone. For messages to both, the send time must fall inside **both** windows; otherwise defer to the next overlap. If there is no overlap within 24h, split the send per person.
  4. **Frequency cap:** at most 1 message per user per day and 3 Seat nudges per place, ever.
  5. **Holdout:** log the intent as `held_out`, send nothing.
  6. **Suppression:** already Plus → no K1; already seated → cancel pending S1–S3.
- `consent.py`: an append-only ledger of `(user_id, channel, purpose, granted, at, source)`. Withdrawing consent takes effect immediately and cancels queued messages.

**Done when:** tests prove each rule, including the Delhi↔Toronto deferral to the correct overlap timestamp and that no intent ever targets a non-joined partner (property test over 1,000 random states).

### Phase 4: Message factory, brand guard and room card (≈3h)
**Goal:** on-brand copy and visuals, robust to LLM failure.

Files: `gtm/factory.py`, `gtm/guard.py`, `gtm/templates/*.yaml`, `gtm/render/room_card.py`, `assets/PixelifySans.ttf`, `tests/test_guard.py`

Spec:
- **Segment × moment caching.** The LLM writes **variants per (trigger, country-group, source, channel)**, cached in SQLite. Per-user personalisation (names, show, day count) is filled into slots **locally**. LLM prompts contain **no personal data**. This keeps cost flat as users grow (V7) and is a privacy point.
- **Writer prompt** includes:
  - the voice examples from `brand.yaml`,
  - the glossary rule,
  - the length limit (WhatsApp share text ≤ 280 characters; email ≤ 90 words),
  - the "flirty fine, never explicit" rule,
  - a ban on unverifiable claims,
  - a JSON output schema.
- **Guard** (both stages must pass):
  1. **Deterministic lint:** banned phrases, unexplained glossary terms on first use, service-logo or emoji-logo references, `!!`/ALL CAPS hype, missing AI-label flag for public content, price/currency matching the recipient's country (₹149/₹1,199 for IN; $3.99/$29.99 otherwise).
  2. **LLM judge:** a rubric scored 1–5 on warmth, clarity of what the feature does, and fit to the moment; pass is ≥4 on all. Uses the cheapest model; returns JSON.
  - On fail, regenerate with the failure reasons, at most 2 times, then fall back to the hand-written template in `templates/`. **Every message stores its provenance:** model, prompt hash, guard results, regeneration count, fallback flag.
- **Room card renderer** (Pillow, 1080×1080 and 1080×1920):
  - pixel couch, inviter character seated, an empty seat with a soft glow, the fire,
  - text in Pixelify Sans: "{inviter} saved you a seat.",
  - Paper background, Ink 6px border, hard shadow,
  - no photos, no logos.
  - Characters are drawn from simple pixel sprites defined in code: 8 colourways, no external art required. Use starter-pack art if it ever arrives.
- **Mock provider:** deterministic on-brand output. When `CHAOS_BAD_DRAFT=1`, the first draft is "Unlock premium engagement features now!!" so the guard rejection can be demoed.

**Done when:** `pytest tests/test_guard.py` passes known-bad and known-good fixtures; `python -m gtm.render.room_card --demo` writes PNGs to `out/cards/`; with `LLM_PROVIDER=mock` the whole factory runs offline.

### Phase 5: Founder console (≈3h)
**Goal:** the human in the loop, built to keep founder minutes low.

Files: `console/app.py`, `console/pages/1_Queue.py`, `2_Find.py`, `3_Dashboard.py`, `4_Audit.py`

Spec:
- **Queue:**
  - cards grouped by trigger, each showing the message, the room card, recipient time and channel, guard scores and why it fired;
  - buttons: Approve, Edit-and-approve, Reject (with a reason chosen from a list);
  - **Batch approve** for a group of templated messages;
  - keyboard shortcuts;
  - a target of **≤10 minutes a day**.
- **Approval tiers** (shown in the run sheet):
  - Tier A (always individually approved): anything public (posts, replies) and anything new.
  - Tier B (approved as a template, then auto-sent): S0–S3, W1–W5 and K2 to consenting users. v1 ships with everything in Tier A; Tier B is the documented 10× plan.
- **Dashboard (per couple):**
  - WCW per week,
  - 72h seat rate (treated vs holdout),
  - week-2 return,
  - Plus per 100 week-2 couples,
  - funnel with 1a/1b split,
  - channel allocator table,
  - founder minutes logged,
  - cost to date,
  - guard pass rate,
  - consent withdrawals (a guardrail metric).
- **Audit:** every intent → decision → message → approval → send, filterable by place, exportable as CSV.
- Palette and Pixelify Sans are applied via injected CSS.
- Optional and behind a flag: Telegram bot approval (`TELEGRAM_BOT_TOKEN`).

**Done when:** with replay running, items appear in the queue live, approval moves them to the outbox, and the dashboard updates without a page reload (Streamlit auto-refresh every 2 seconds).

### Phase 6: Stage 1 Find, compliant intent radar (≈3h)
**Goal:** find couples at the moment they go long-distance, without breaking platform rules.

Files: `find/sources/bluesky.py`, `find/sources/clipper.py`, `find/fixtures/public_posts.json`, `find/score.py`, `find/reply.py`, `find/calendar.py`, `find/gaps.py`, `find/fixtures/gsc_queries.csv`, `find/links.py`

Spec:
- **Sources:**
  - **Bluesky** official API `app.bsky.feed.searchPosts`, using an app password if search requires auth. Queries come from `config/find_queries.yaml` (for example "long distance" plus "watch together", "moving for uni", "study abroad boyfriend").
  - **Clipper:** the founder pastes a URL and text from any site they browse (Reddit, Quora, Discord). **No automated Reddit access** (V2).
  - **Fixtures:** about 30 paraphrased public-style posts for offline demos, labelled as fixtures.
  - Store post text and URL only, **never** author handles beyond what a reply needs, with 30-day retention.
- **Scorer** (LLM → JSON):
  - `moment ∈ {going_ldr, watch_together, early_ldr_struggle, international_couple, other}`,
  - `fit 0–10`, `urgency`,
  - `risk_flags ∈ {possible_minor, distress, abuse, breakup, self_promo_banned_space}`.
  - **Any risk flag means no promotional reply.** Distress posts are hidden from the queue entirely.
- **Reply drafter:** helpful first. It answers the actual question, and mentions Soultied only if it solves the stated problem, with **disclosure** ("I'm building Soultied, so I'm biased"). Includes a tagged link from `links.py` (`?src=<channel>&d=<draft_id>`). Never auto-posts; **the founder posts by hand.**
- **Moment calendar:** `config/moments.yaml` lists editable dated windows (intake departures, results days, joining dates, semester starts, graduation). The engine produces a content calendar 3 weeks ahead: 3 post drafts a week (carousel script, reel script, caption) starring **Aanya and Rohan, labelled as fictional characters**, with an AI-made label where the platform asks for one.
- **Gap finder:** reads `gsc_queries.csv` (mocked Search Console export, V3), clusters queries, subtracts pages that already exist (`/watch/<service>/`), and drafts briefs for the top 5 gaps.
- **Channel allocator:**
  - Beta(1 + seated, 1 + unseated) per source × sign-ups per founder-hour → expected whole couples per founder-hour.
  - Recommends the next week's founder-minute split.

**Done when:** the Find page shows scored posts with risk-flagged ones excluded, a reply draft with disclosure and a tagged link, a 3-week calendar, 5 gap briefs and the allocator table; everything runs offline on fixtures, and Bluesky runs live when a key is present.

### Phase 7: Stage 3 Keep & Grow (≈2h)
**Goal:** Plus at shared moments, renewal, win-back and referral.

Files: `gtm/keep.py`, `tests/test_keep.py`

Spec:
- **K1 Plus offer:**
  - Names the exact limit ("That was your 3rd movie night this month").
  - Says "one of you pays, you both get it".
  - Shows the country-correct price and, for web purchases, mentions the 7-day refund.
  - Goes to both users in the overlap window.
- **K2 renewal:** for India codes; "Your Plus ends Friday. Nothing renews by itself, so here's your code link." Tracks the renewal rate.
- **K3 win-back:** one message, built from the couple's own last moment; no guilt language.
- **K4 referral:** at a peak moment, ask "Know another couple who's apart?" with a personal link, plus an optional couples-board opt-in (V5). Referred places are tagged `source=referral`, and their seat rate is tracked (expected to be near word of mouth's 55%).

**Done when:** tests pass for suppression (Plus couples get no K1; K1 never fires when only one partner is active) and for country-correct pricing.

### Phase 8: Simulation and impact (≈2h)
**Goal:** a defensible impact range, produced by code, not by slides.

Files: `sim/response_model.py`, `sim/run_experiment.py`, `out/impact.csv`, `out/charts/*.png`

Spec:
- **Response model** (all in `assumptions.yaml`):
  - each delivered Seat nudge multiplies the partner's join hazard over the next 24h by `lift_k` (S0: 1.6, S1: 1.5, S2: 1.4, S3: 1.2);
  - a deferred (quiet-hours) send gets +10% vs a raw-time send;
  - no-consent in-app cards get 0.5× lift;
  - recovered couples have week-2 retention × 0.85 (they were the hesitant ones);
  - the week-1 plan adds +8 points to week-2 return;
  - K1 lifts Plus conversion among eligible couples × 1.3.
- **Runs:** baseline (machine off) vs machine on, same seed. Pessimistic / expected / optimistic = lifts × 0.5 / 1.0 / 1.5.
- **Output table** (for the deck):

| Scenario | Seat rate | WCW (8 weeks) | Plus couples |
|---|---|---|---|

  …plus incremental seat rate vs holdout, cost per whole couple (₹ tools + founder hours at a stated ₹/hour) and charts in the brand palette.
- **Sanity gate:** baseline must reproduce the appendix within ±3 points, or the run fails.

**Done when:** `make impact` writes the CSV and charts; the expected scenario is roughly 25–35 Plus couples vs 20 baseline, and every number traces back to a line in `assumptions.yaml`.

### Phase 9: Hardening, demo switches and handover (≈2h)
Files: `README.md`, `RUN_SHEET.md`, `scripts/demo.sh`, `Makefile`

Spec:
- `make demo`: reset DB → generate (seed 42, chaos on) → start API, replay at speed 3600 and the console → open the browser at the queue.
- Switches for scripted failures:
  - `CHAOS_BAD_DRAFT=1` (guard rejects a draft, then regenerates),
  - `LLM_DOWN=1` (provider raises an error, so the fallback template is used and labelled),
  - `--chaos` (messy events).
- The quiet-hours and no-consent couples are always present.
- README (for the founder):
  - a 10-minute setup;
  - how to plug in real events: Soultied POSTs the same JSON to `/events`;
  - how to switch from mock to a real LLM;
  - how to withdraw consent or delete a user (`DELETE /users/{id}` removes the ledger entries, queued messages and raw events).
- `RUN_SHEET.md`, one page:
  - schedule (hourly trigger scan; daily queue at 21:00 IST, ~10 minutes; weekly Find session ~60 minutes; weekly calendar approval ~20 minutes),
  - approval tiers,
  - founder hours a week (target ≤2.5),
  - monthly cost table (fill in from current prices at build time; target ≤ ₹1,500 of the ₹4,000 cap),
  - **what breaks first at 10×:**
    1. approval queue, fixed with Tier B template approval;
    2. email deliverability, fixed with a sending domain plus SPF/DKIM/DMARC and warm-up;
    3. SQLite write contention, fixed by moving to Postgres;
    4. Bluesky rate limits, fixed with backoff and query rotation.
    LLM cost is **not** on the list, thanks to segment caching.

**Done when:** a fresh clone with `make setup && make demo` works offline in under 5 minutes; all tests pass; `make export` zips the repo without `.env` or the DB.

### Phase 10: Submission assets (human-led, Claude assists)
1. **Demo video (≤5:00), scripted:**

| Time | Shows |
|---|---|
| 0:00–0:20 | The problem, in one line: "A place with one seat filled is a lonely room." |
| 0:20–0:45 | `make demo`; the calibration printout matches the appendix (states the data is synthetic). |
| 0:45–2:00 | Aanya & Rohan: S1 drafted → guard rejects the bad draft → regenerated → founder approves → room card → partner joins → W1. |
| 2:00–2:40 | Failure handling: the Delhi↔Toronto send deferred to 09:12 overlap; no-consent → in-app card; `LLM_DOWN` → fallback template. |
| 2:40–3:20 | Find: risk-flagged post excluded, disclosed reply draft, gap briefs, allocator. |
| 3:20–3:50 | Keep: K1 Plus offer, and the already-Plus couple suppressed; K2 renewal. |
| 3:50–4:40 | Dashboard: treated vs holdout seat rate, impact range, cost per whole couple. |
| 4:40–5:00 | Close. |

2. **Deck (≤10 slides):**
   1. The lonely room (Leak 1a/1b split)
   2. Couples, not users: channel truth table
   3. The principle: equip the inviter, never message the partner
   4. Funnel map: trigger / what goes out / who sends / number, for all three stages
   5. The machine (architecture)
   6. Seat stage live outputs (room card, nudges, week-1 plan)
   7. Find and Keep outputs
   8. Impact range plus holdout method
   9. Cost, founder hours and run sheet summary
   10. Risks and what we deliberately didn't do (no Reddit API, no partner contact, no fake proof)

   Use only Pixelify Sans and the palette; name services in words, never logos.
3. **Pre-submit checklist** (case page 10): PDF ≤10 slides; video ≤5:00 and opens without sign-in; repo plus setup notes; run sheet is one page; all data mocked or public; nobody contacted without approval.

---

## 4. Explicitly out of scope (say so in the deck)
- Messaging an invited partner before they join.
- Automated Reddit scraping or API use.
- Auto-posting anywhere.
- Invented testimonials or "real couple" claims.
- Paid ads (an optional capped test can be shown separately, not built).
- Changes to Soultied's real app. Recommendations only: the room-card invite preview, a `meta.expires_at` on `plus_started`, and a `consent` purpose field.

## 5. Risk register (top 5)

| Risk | Mitigation |
|---|---|
| Synthetic data seen as "made-up results" | Calibration gate + labelled assumptions + holdout method + range, not a point |
| LLM or API outage during the live finale | Mock provider + fallback templates; whole demo runs offline |
| Nudges feel naggy | Cap of 3 per place ever, stop rule, quiet hours, withdrawal-rate guardrail |
| Brand drift | Two-stage guard + provenance + founder approval |
| Platform rule changes (Bluesky and others) | Adapters isolated; clipper path always works |
