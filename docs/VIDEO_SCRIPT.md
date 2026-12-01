# Demo video script (5:00 max)

**Before you record:** install once (see README), close other apps, hide notifications, and set the browser zoom to 90%. Do one practice run. Record your whole screen at 1080p. **Every screen must be running live**, because a walk through slides doesn't count.

Start the demo with the "bad first draft" failure switched on:

- Windows (PowerShell): `$env:CHAOS_BAD_DRAFT=1; python -m scripts.demo`
- Mac or Linux: `CHAOS_BAD_DRAFT=1 make demo`

Time pauses at each demo couple. Press **A** to approve, after clicking an empty part of the page. Messages usually come up in this order, but it can vary. If another one comes up first, approve it and carry on.

| Time | Do | Say |
|---|---|---|
| 0:00–0:20 | Show the terminal starting | "A room with one empty seat is a lonely room. In the case, 57% of rooms never get their second person. Most of those invites *were* sent. The partner just never came in. So we built a machine that works on both sides of the invite." |
| 0:20–0:35 | Point to the calibration table | "Every couple here is made up. Every step matches the case within 3 points, or the demo won't start. Duplicate, late and incomplete events are added on purpose." |
| 0:35–0:55 | **S0, `plc_never_shared`:** the room card. Press **A** | "Meera built a room but never sent the invite. We never message her partner, who hasn't agreed to anything. We give Meera something lovely to send." |
| 0:55–1:25 | **S1, `plc_aanya_rohan`:** scroll to the rejected draft, then press **A** | "Aanya and Rohan are fictional. The AI's first draft here was a planned bad one: 'Unlock premium engagement features'. The guard blocked it, and the rewrite passed. Her name was filled in on this computer, not by the AI." |
| 1:25–1:45 | **W1, `plc_delhi_toronto`:** both send times. Press **A** | "It's 3 a.m. in Delhi, so this waits for 7:30 p.m. in Delhi, which is 9 a.m. in Toronto, when they're both awake." |
| 1:45–2:00 | **K1, `plc_movie_limit`:** limit, price, refund. Press **A** | "Their fourth movie night: the right moment for Plus. One of you pays, you both get it." |
| 2:00–2:40 | **Doorway page:** tab **A · Today**, then **C · Peek and plan**, scroll down. Then the link preview | "Here's what nobody else looks at: what the partner sees. Today, they tap the link and hit a sign-in wall. No name, no room, no plan. Page C says Aanya saved them a seat, shows the room, and offers Friday 9 p.m., converted to *their* time by their own browser, so we never learn where they live. In chat, the link arrives with this card." |
| 2:40–3:15 | **Dashboard:** scroll to **Partner page test**, then **Simulated impact** | "No one has published how much a better invite page helps, so we don't pretend. We test it. At Soultied's traffic, a small gain can't be proven in eight weeks, and we say so. So the plan is: ship page C to 80%, keep 20% on today's page, and roll back if the alarm fires. In our simulation, nudges plus the new page take rooms with a second person from 42% to about 49%." |
| 3:15–3:45 | **Brief page:** scroll through the decisions and the checks | "A dashboard shows numbers. The Monday brief says what to do, in fifteen minutes. It finds the bigger leak, here invites sent but not joined, and puts the partner page first. And if withdrawals or costs go over a limit, the first decision becomes Stop." |
| 3:45–4:10 | **Find:** load the demo posts, open one reply | "Find helps first, and says who's building Soultied. Posts that suggest a minor, distress or abuse never get a reply. The founder posts by hand. We never touch Reddit's API." |
| 4:10–4:25 | **Audit:** choose `plc_holdout` | "Every decision is logged with a reason. This couple is in the holdout, so it got no nudges, and that's how the lift is measured fairly." |
| 4:25–4:50 | Cut to the AI-down clip (see below) | "If the AI goes down, labelled hand-written templates are used, and the founder still approves each one. The whole demo runs offline." |
| 4:50–5:00 | Show the Queue | "Two seats. One room." |

**Record the AI-down clip separately**, then add it at 4:25. Stop the first demo with Ctrl+C, then run `$env:CHAOS_BAD_DRAFT=0; $env:LLM_DOWN=1; python -m scripts.demo` (Mac or Linux: `LLM_DOWN=1 make demo`) and show "Hand-written template (reason: llm_error)" under a message.

**Please don't say** that these results are real, that Aanya and Rohan are real, that the partner page's effect is measured, that the AI, Bluesky or email were tested live, or that Tier B is built. The replay follows a script, so Rohan joins because of the script, not because of the nudge.

## Before you submit (due 2 Dec, 12:00 PM IST)

- [ ] `docs/deck.pdf` has 10 slides or fewer. Add your team name if Unstop asks for it
- [ ] The video is 5:00 or shorter, and the link opens in a private window **without signing in**
- [ ] `python -m pytest` passes, then `python -m scripts.export_zip` creates `soultied-gtm.zip`. Attach the zip
- [ ] `docs/run_sheet.pdf` is one page
- [ ] All user data is made up or public, and nobody was contacted without approval
- [ ] Submit early, because late entries aren't judged
