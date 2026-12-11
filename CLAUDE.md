# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

# Soultied GTM Machine

This folder is the repo root (there is no nested `soultied-gtm/`). `PROGRESS.md` says which phase is done and records every ruling that departs from `PLAN.md`; read it first. Where they differ, `PROGRESS.md` wins. Code freeze: 2 Dec 2026, 06:00 IST.

You are building the repo described in `PLAN.md`. Read `PLAN.md` section 0 (verified facts) and section 3 (phases) before writing code.

## How to work
- Build **one phase at a time**, in order. Finish a phase only when its **Done when** checks pass. Run them yourself and paste the output into the phase summary.
- After each phase, update `PROGRESS.md` with: what was built, the check output, open issues, and the next phase.
- Prefer small, pure functions. Triggers and policy rules are pure: `(state, now) -> decision`. No I/O inside them.
- **No magic numbers in code.** Simulated behaviour goes in `config/assumptions.yaml` with an `ASSUMPTION:` comment. Policy settings (quiet hours, caps, trigger timings, holdout %, prices, model IDs) go in `config/settings.yaml`. Never tune assumptions to reach a target result.
- Default to `LLM_PROVIDER=mock`. The full demo must run **offline**.
- Write a test with every rule. Use fixed seeds. Tests must run in under 30 seconds.

## Hard rules (never break these)
1. Never create a message whose recipient is a partner who has not joined (`partner_joined` missing).
2. Never send personal data (names, emails, user IDs, post authors) in an LLM prompt. Fill personal slots locally after generation.
3. Never auto-post publicly. Public content is always a draft for the founder to post by hand.
4. Never automate Reddit access (API or scraping). Use the clipper for Reddit.
5. Never invent testimonials, reviews or "real couple" claims. Aanya and Rohan are labelled fictional everywhere they appear.
6. Real email sends go only to addresses in `TEST_INBOX_ALLOWLIST`. Otherwise the outbox is a mock.
7. Brand: Pixelify Sans for headings, labels and pictures; `body_font` from `config/brand.yaml` for body text (readability, decided 11 Dec 2026); palette from `config/brand.yaml`; no service logos (one exception, ruled 11 Dec 2026: the prototype draws the share apps' own icons, WhatsApp, Snapchat, Instagram and Messages, where Aanya picks how to send and on Rohan's screens; streaming services are still named in words only); flirty is fine, explicit never.
8. Never commit `.env`, databases or API keys.

## Commands
- `make setup`: create the venv and install requirements
- `make test`: run pytest
- `make gen`: generate synthetic events (seed 42)
- `make demo`: reset, generate with chaos on, run the API, replay and the console
- `make impact`: run the baseline vs machine experiment and write `out/impact.csv` and the charts
- `make api` / `make console` / `make tick`: run it for real (`tick` is the hourly scan, run from cron)
- `make calibrate`: check the baseline against the case appendix
- `make deck`: rebuild `docs/deck.pdf` from `out/impact.csv` (run `make impact` first; needs Chrome)
- `make export`: zip the repo for submission (excludes `.env`, `*.db`, `out/`)
- Use `.venv/bin/python` (3.11); the system `python3` is 3.9.
- One test: `.venv/bin/python -m pytest tests/test_policy.py -k holdout`
- `.venv/bin/python -m sim.generate --seed 42 --weeks 8 --out data/events.jsonl [--chaos]`, then `-m sim.calibrate`
- Failure switches: `CHAOS_BAD_DRAFT=1`, `LLM_DOWN=1`

## Architecture
`sim/` → `POST /events` → couple state → triggers + policy → message factory + guard → founder approval (Streamlit) → outbox. `find/` is a side branch that only makes drafts.

- The unit is the place (couple), not the user. Real Soultied would call the same `/events` contract as the simulator.
- State is a pure fold over stored raw events (idempotent by hash, sorted by `at`). A late event refolds its place. Sent messages are machine history, not events, so they're joined on and never lost in a refold.
- Triggers decide that a moment exists. Policy decides whether, who, when and which channel, with a `reason_code`. The factory writes the content. Keep these separate.
- Policy runs twice: when drafting, and again at send time, because the couple may have moved on while a draft waited for approval.
- No consent means an in-app card, never a silent drop. Nothing is sent without founder approval.
- `now` always comes from `gtm/clock.py` and is passed in. Only founder-time tracking reads the wall clock.
- Copy is cached per (trigger, country group, source, channel) and slots are filled locally. Draft → lint → judge → up to 2 regenerations → template fallback, with provenance stored.

## Gotchas
- `letter_opened` is one event meaning BOTH partners opened it (case page 11). Other events credit only their `user_id`.
- "Second seat" means joined within 7 days of the place being built (case page 13). Later joins exist but don't count.
- Holdout uses `hashlib`, never `hash()` (which changes per process), and only applies to S0–S3.
- A `BUILT`/`SHARED` place has no partner. S0–S3 recipients are always the inviter.
- Event consent carries no purpose: it grants `couple_updates` only. `offers` needs `meta.consent_purposes`.
- An explicit withdrawal is never undone by a later event's consent snapshot.

## Layout
`gtm/` core engine · `sim/` synthetic world and experiments · `find/` Stage 1 · `console/` Streamlit UI · `config/` YAML · `tests/` · `out/` generated artifacts

## Style
- Python 3.11, type hints, pydantic v2 models, f-strings, `pathlib`.
- Log decisions as structured JSON lines (`out/decisions.jsonl`) with a `reason_code`.
- User-facing copy lives in templates or the LLM, never inline in Python.
