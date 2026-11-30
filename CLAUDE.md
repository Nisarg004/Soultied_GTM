# CLAUDE.md: Soultied GTM Machine

You are building the repo described in `PLAN.md`. Read `PLAN.md` section 0 (verified facts) and section 3 (phases) before writing code.

## How to work
- Build **one phase at a time**, in order. Finish a phase only when its **Done when** checks pass. Run them yourself and paste the output into the phase summary.
- After each phase, update `PROGRESS.md` with: what was built, the check output, open issues, and the next phase.
- Prefer small, pure functions. Triggers and policy rules are pure: `(state, now) -> decision`. No I/O inside them.
- Every behavioural number goes in `config/assumptions.yaml` with an `ASSUMPTION:` comment. **No magic numbers in code.**
- Default to `LLM_PROVIDER=mock`. The full demo must run **offline**.
- Write a test with every rule. Use fixed seeds. Tests must run in under 30 seconds.

## Hard rules (never break these)
1. Never create a message whose recipient is a partner who has not joined (`partner_joined` missing).
2. Never send personal data (names, emails, user IDs, post authors) in an LLM prompt. Fill personal slots locally after generation.
3. Never auto-post publicly. Public content is always a draft for the founder to post by hand.
4. Never automate Reddit access (API or scraping). Use the clipper for Reddit.
5. Never invent testimonials, reviews or "real couple" claims. Aanya and Rohan are labelled fictional everywhere they appear.
6. Real email sends go only to addresses in `TEST_INBOX_ALLOWLIST`. Otherwise the outbox is a mock.
7. Brand: only Pixelify Sans; palette from `config/brand.yaml`; no service logos; flirty is fine, explicit never.
8. Never commit `.env`, databases or API keys.

## Commands
- `make setup`: create the venv and install requirements
- `make test`: run pytest
- `make gen`: generate synthetic events (seed 42)
- `make demo`: reset, generate with chaos on, run the API, replay and the console
- `make impact`: run the baseline vs machine experiment and write `out/impact.csv` and the charts
- `make export`: zip the repo for submission (excludes `.env`, `*.db`, `out/`)

## Layout
`gtm/` core engine · `sim/` synthetic world and experiments · `find/` Stage 1 · `console/` Streamlit UI · `config/` YAML · `tests/` · `out/` generated artifacts

## Style
- Python 3.11, type hints, pydantic v2 models, f-strings, `pathlib`.
- Log decisions as structured JSON lines (`out/decisions.jsonl`) with a `reason_code`.
- User-facing copy lives in templates or the LLM, never inline in Python.
