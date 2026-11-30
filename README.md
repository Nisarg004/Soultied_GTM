# Soultied GTM machine

A go-to-market machine for [Soultied](https://soultied.app) that **wins couples, not users**. It spots the moment a couple needs a nudge, works out whether, when and how to reach them, and drafts a message in Soultied's voice. Then it waits for you to approve.

> **All couples and results here are simulated.** They're calibrated to the case appendix (page 13). Aanya, Rohan and every other named couple are fictional.

## Set up (about 10 minutes)

You need macOS or Linux and Python 3.11. Installing packages needs the internet; after that, everything runs offline.

```bash
make setup
make test
CHAOS_BAD_DRAFT=1 make demo
```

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
| `gtm/` | The engine: state, triggers, policy, messages, guard, API |
| `find/` | Post scoring, reply drafts, content calendar, page gaps, channel allocator |
| `console/` | The founder's screens: queue, Find, dashboard, audit |
| `sim/` | Simulated couples, calibration and the impact experiment |
| `config/` | Policy settings, **labelled assumptions**, brand rules, seasonal dates |

See [RUN_SHEET.md](RUN_SHEET.md) for the weekly routine, costs and what breaks first. See [PROGRESS.md](PROGRESS.md) for test results, known limits and every place the build differs from the plan. `make export` creates a zip without secrets, databases or generated files.

The Pixelify Sans font is under the SIL Open Font License ([assets/OFL.txt](assets/OFL.txt)).
