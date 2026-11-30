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
| R13 | All work is local git commits on the `build` branch; nothing is pushed | The fresh-clone check needs a repo | None |

## Phase 0: Scaffold and contracts. DONE
Built config, the event schema, clocks (real, simulated and shared through SQLite), the database, and the LLM providers (mock, Claude, Gemini).
```
$ make setup && make test        -> 12 passed
$ python -c "from gtm.schema import Event"   -> ok
case page 11 example event       -> validates (tests/test_schema.py)
```
Open: live Claude, Gemini and Bluesky calls are untested because there are no keys on this machine.
