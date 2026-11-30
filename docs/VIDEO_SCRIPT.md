# Demo video script (5:00 max)

**Before you record:** run `make setup` and `make impact`. Close other apps, hide notifications, and set the browser zoom to 90%. Do one practice run. Record your whole screen at 1080p. **Every screen must be running live**, because a walk through slides doesn't count.

Run `CHAOS_BAD_DRAFT=1 make demo`. Time pauses at each demo couple. Press **A** to approve, after clicking an empty part of the page. Messages usually come up in this order, but it can vary. If another one comes up first, approve it and carry on.

| Time | Do | Say |
|---|---|---|
| 0:00–0:20 | Show the terminal | "A room with one empty seat is a lonely room. In the case, 57% of rooms never get their second person within a week. So we built a machine that wins couples, not users." |
| 0:20–0:45 | Start the demo and point to the calibration table | "Every couple here is made up. Every step matches the case within 3 points, or the demo won't start. We've also added duplicate, late and incomplete events on purpose." |
| 0:45–1:05 | **S0, `plc_never_shared`:** show why it was sent and the room card. Press **A** | "Meera built a room but never sent the invite. We never message her partner, who hasn't joined. We give Meera something lovely to send." |
| 1:05–1:40 | **S1, `plc_aanya_rohan`:** scroll to the rejected draft, then press **A** | "Aanya and Rohan are fictional. Her invite has been waiting 6 hours. The AI's first draft was a bad one we planned: 'Unlock premium engagement features'. The guard blocked it, and the rewrite passed. Aanya's name was filled in on this computer, not by the AI." |
| 1:40–1:55 | **S1, `plc_no_consent`:** point to "in-app". Press **A** | "Zoya hasn't agreed to emails, so she gets a card on her next visit instead." |
| 1:55–2:20 | **W1, `plc_delhi_toronto`:** point to both send times. Press **A** | "It's about 3 in the morning in Delhi. So this waits for 7:30 p.m. in Delhi, which is 9 a.m. in Toronto, when they're both awake." |
| 2:20–2:40 | **K1, `plc_movie_limit`:** point to the limit, price and refund. Press **A**. If other cards come up first, such as Zoya's S2 or a W2, approve them and cut them from the video | "They've used their three free movie nights together, so this is the right time to offer Plus. One of you pays, you both get it." |
| 2:40–2:55 | Keep pressing **A** until `plc_aanya_rohan` **W1** comes up | "Rohan has joined, so the Seat nudges have stopped. Now they get a first-week plan that skips anything they've already done." |
| 2:55–3:15 | **K2, `plc_in_renewal`**, then Audit: choose `plc_already_plus`, then `plc_holdout` | "Plus doesn't renew by itself in India, so we remind whoever paid. The Audit page shows why each message was held back: this couple already has Plus, and this one is in our holdout group." |
| 3:15–3:55 | **Find:** load the demo posts, open a reply, then **Page gaps** | "Posts that suggest a minor, distress or abuse are hidden and never get a reply. Each reply helps first, and if it mentions Soultied, it says who's building it. The founder posts it by hand. We don't use Reddit's API. These gaps come from made-up search data." |
| 3:55–4:35 | **Dashboard:** whole couples and the channel table, then scroll to **Simulated impact** | "In our simulation, the machine adds about 7 Plus couples in 8 weeks, going from 20 to about 27. The range is 24 to 31. Approving once a day halves the Seat lift. The live comparison waits for enough couples before showing a number, and proving this lift with a 10% holdout would take over two years. So to learn faster, use a 50% holdout." |
| 4:35–4:55 | Cut to the AI-down clip you recorded separately (see below) | "If the AI goes down, the machine uses labelled, hand-written templates, and the founder still approves each one. This demo runs fully offline." |
| 4:55–5:00 | Show the Queue | "Two seats. One room." |

**Record the AI-down clip separately**, then add it at 4:35. Stop the first demo with Ctrl+C, run `LLM_DOWN=1 make demo`, and show "Hand-written template (reason: llm_error)" under a message.

**Please don't say** that these results are real, that Aanya and Rohan are real, that the AI, Bluesky or email were tested live, or that Tier B is built. The replay follows a script, so Rohan joins because of the script, not because of the nudge.

## Before you submit (due 2 Dec, 12:00 PM IST)

- [ ] `docs/deck.pdf` has 10 slides or fewer. Add your team name if Unstop asks for it
- [ ] The video is 5:00 or shorter, and the link opens in a private window **without signing in**
- [ ] `make test` passes, then `make export` creates `soultied-gtm.zip`. Attach the zip
- [ ] `RUN_SHEET.md` fits on one page when you export it as a PDF
- [ ] All user data is made up or public, and nobody was contacted without approval
- [ ] Submit early, because late entries aren't judged
