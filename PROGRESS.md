# Progress

## Rulings (where the build departs from PLAN.md, and why)
| # | Ruling | Why | Cost if wrong |
|---|---|---|---|
| R1 | Demo places have a forced holdout value in `settings.yaml` | SHA-256 puts `plc_holdout` in the treated group, and `plc_movie_limit` / `plc_already_plus` in the holdout | None outside the demo |
| R2 | The cap of 3 Seat nudges counts S0–S3 only; S1 is skipped if S0 was sent | There are 4 nudges but a cap of 3, and S3 must stay the last one | One fewer early nudge for slow sharers |
| R3 | Holdout applies to S0–S3 only | Section 1.5 says "no Seat nudges"; otherwise it would also block renewal reminders | The holdout doesn't measure Keep |
| R4 | "1 message a day" means the recipient's local calendar day | A rolling 24h would delay S2 after S1 | Two messages can be under 24h apart |
| R5 | `letter_opened` is one event that counts as both partners | Case page 11 defines it that way; PLAN expected one event from each partner | If real events are per person, WCW would be overstated |
| R6 | `second seat` = joined within 7 days; later joins exist but don't count | Case page 13 | None |
| R7 | Event consent grants `couple_updates` only; offers need `meta.consent_purposes` | V5: never assume consent. A plain yes to email isn't a yes to offers | Fewer offer emails (they become in-app cards) |
| R8 | Push is off until the iPhone app launches | Case page 3 | One setting to change |
| R9 | Policy is checked again at send time; unapproved drafts are replaced by newer nudges, and old ones expire | Drafts wait for approval while the couple moves on | None |
| R10 | Clipped post text is stripped of handles, emails, links and phone numbers before scoring | Hard rule 2 | The scorer sees slightly less context |
| R11 | Overlap times are exact (09:00 Toronto = 19:30 Delhi), not the 09:12 in the video script | Nothing in the plan adds 12 minutes | Update the video script (done) |
| R12 | No Telegram approvals | Optional in the plan, and it would send partner names to another company | None |
| R14 | Seat nudges use the couple's own invite link, from an optional `meta.invite_url` (soultied.app only). Without one, the text says to paste their invite link | A link to the homepage can't seat a partner, and no event in the case carries the real one | A product change to recommend to Soultied |
| R13 | All work is local git commits on the `build` branch; nothing is pushed | The fresh-clone check needs a repo | None |

## Phase 0: Scaffold and contracts. DONE
Built config, the event schema, clocks (real, simulated and shared through SQLite), the database, and the LLM providers (mock, Claude, Gemini).
```
$ make setup && make test        -> 12 passed
$ python -c "from gtm.schema import Event"   -> ok
case page 11 example event       -> validates (tests/test_schema.py)
```
Open: live Claude, Gemini and Bluesky calls are untested because there are no keys on this machine.

## Phase 1: Synthetic world. DONE
Built the seeded hidden world (`sim/world.py`), event generation with chaos mode, the 9 fictional demo couples, and the calibration gate. Outcome draws are stratified to cut random noise; the rates themselves aren't changed.
```
$ python -m sim.generate --seed 42 --weeks 8 --out data/events.jsonl   -> 10,509 events in 0.2s
$ python -m sim.calibrate                                              -> exit 0
Sign-up -> place built                   74.5%     74.4%   +0.1  ok
Place -> second seat (7 days)            42.4%     42.6%   -0.2  ok
Second seat -> both back, week 2         44.0%     43.9%   +0.1  ok
Week 2 -> Plus in 30 days                 7.3%      7.3%   +0.0  ok
```

## Phase 2: Ingestion and couple state. DONE
Built `POST /events` (idempotent, batch, optional token), the pure state fold, storage, and replay on a shared clock. A clean file and a chaos file were each replayed through a real API process:
```
1473 1473 places; differ: 3 | not explained by missing fields: [] | differ on a key field: []
anomalies [('join_without_share', 2)]
tests: 44 passed
```
The 3 places that differ are ones where chaos deleted information (an invite or a time zone) that no refold can recover.

## Phase 3: Policy engine. DONE
Built 13 pure triggers, the six ordered rules, the append-only consent ledger, sticky withdrawal, and erasure.
```
tests: 96 passed
- Delhi/Toronto: due 03:10 IST 22 Nov -> sent 14:00 UTC (19:30 Delhi, 09:00 Toronto)
- 1,000 random couples x 8 times: no message ever aimed at a partner who hasn't joined
- Auckland + London with guessed zones: no shared window -> sent separately
```
Erasing a user also closes their places and deletes the partner's copies of those messages, which name the erased user. A one-way hash of the user ID stays, so late events can't bring them back.

## Phase 4: Message factory, brand guard and room card. DONE
Built the prompt builder (it can't receive personal data), the variant cache, the two-stage guard, template fallbacks, local slot filling with name cleaning, and the room card renderer.
```
$ pytest                               -> 141 passed
$ python -m gtm.render.room_card --demo -> 16 PNGs in out/cards/ (checked by eye)
```
All 13 templates and all 13 mock drafts pass the guard. The two-stage guard, the bad first draft, 2 failed regenerations, malformed replies and `LLM_DOWN` are all tested.

## Phase 5: Founder console. DONE
Built the pipeline (scan, draft, approve, re-check, send), mock/allow-listed outbox, founder time tracking, and the Streamlit console. A full live run through the real API, with chaos and bad first drafts on and a script approving drafts, gave the expected result for all 9 demo couples:
```
delhi_toronto  W1 drafted 22:45 UTC -> quiet_hours_deferred -> sent after 14:00 UTC (19:30 Delhi / 09:00 Toronto)
already_plus   K1 suppressed_already_plus       holdout     S1-S3 held_out, nothing sent
no_consent     S1-S3 in-app cards only          movie_limit K1 to both   in_renewal K2 to payer   quiet K3 to both
messages: 1,866 sent (mock), 20 cancelled as no longer relevant, 21 approved and waiting
volume: about 130 moments a day, so the queue batches them by text
```
Checked in Chrome with screenshots. Fixed: the font joined "fi" into what looked like an "A", so ligatures are off. Simulated time pauses while a demo couple's draft waits for the founder.

## Phase 6: Find. DONE
Built the clipper, the read-only Bluesky adapter, scrubbing, risk checks in both code and the LLM, reply drafts, a 3-week calendar, 5 gap briefs and the channel allocator. All of it runs offline.
```
tests: 212 passed
```
- Known limit: name removal relies on patterns, so an unusual name in a post could be missed. Posts about abuse, distress or possible minors are never sent to an LLM and their text isn't kept, whenever the code rules catch them. If only the LLM flags one, its text has already been sent to the LLM, but it still isn't kept.
- Not tested live: Bluesky (no account here; the docs don't say whether search needs a login, so both ways are supported).
- The gap finder's search data is made up.

## Phase 7: Keep & Grow. DONE
The K1–K4 triggers, rules and copy were built in Phases 3–4. This phase added renewal and referral tracking (`gtm/keep.py`, shown on the dashboard) and end-to-end tests: each partner sees their own country's price, Plus couples get no offer, and buying or renewing cancels a waiting message.
```
tests: 223 passed
```

## Phase 8: Simulation and impact. DONE
Baseline vs machine on the same couples, averaged over 40 seeded worlds. No assumption was tuned to reach a target. `make impact` takes about 20s and writes `out/impact.csv` and `out/charts/`.
```
Scenario (8 weeks)                        Seat rate  Whole couples  Plus   Seat lift
Baseline (machine off)                       42.4%       272        20.0      -
Pessimistic, approved once a day (v1)        43.8%       302        23.8    +1.6
Expected,    approved once a day (v1)        45.2%       333        27.4    +3.2
Optimistic,  approved once a day (v1)        46.5%       364        31.1    +4.6
Expected, Tier B (sent on time)              47.9%       350        28.8    +6.2
```
- Approving once a day halves the Seat lift. Tier B gets it back.
- A 10% holdout would need about 117 weeks to prove the v1 lift. Even with Tier B and a 50% holdout, it takes about 12 weeks. Use a 50% holdout to learn and 10% to monitor.
- "Seat lift" compares the same couples with the machine on and off. The live dashboard measures treated vs holdout.
- Not modelled: the daily message cap, and approval delays for Week-1 and Keep messages. Both make the results slightly optimistic.
- The response model's biggest assumption is that a nudge lifts the average join hazard, including for couples who would otherwise never join.
