# Demo video script (v2)

**Planned length: 4:49** (limit 5:00, hard stop at 4:55). The full production prompt is [video_prompt.json](video_prompt.json); both files use the same timings. Timings assume about 150 words a minute, so measure the real voice and adjust.

**Voice:** AI-generated, natural Indian English (en-IN). A confident, warm Indian businessman pitching to investors. He speaks for the team that built this, not as Soultied's real founder. Never copy a real person's voice. Show 'Voice: AI-generated' on screen.

**What's new in v2:** Step 8 (the partner's doorway), the honest A/B test (S14) and the Monday brief (S15). Everything runs on Windows with `python -m scripts.demo`.

**Most of the video must be a real screen recording** (planned: about 85%). The competition doesn't count a walk through slides. Motion graphics only support it.

## 0:00–0:16 · The empty seat

> Imagine building a home for two, and only one of you ever walks in. In Soultied's case data, fifty-seven percent of rooms have no second person after a week. We built a machine to fill that seat.

**Film:** Animate layers of docs/img/card-square.png, starting on the empty seat. This is the only full-screen graphic before the close.

**Camera:** Slow push-in on the glowing empty seat, 100% to 112%, then settle on the whole room.

**Graphics:** Use stepped 12 fps pixel motion. The fire flickers with 2 frames. The seat's butter glow pulses once per sentence. '57%' appears on the word 'fifty-seven'.

**On screen:** Two seats, one room · 57% of rooms have no second person after 7 days (case data) · Aanya is fictional. Voice: AI-generated

## 0:16–0:36.5 · The whole product

> Here is the product. A Monday brief with the week's decisions. A queue, where every message is approved. Find, for new couples. A dashboard that counts couples. An audit trail. And the page a partner sees. Every couple is simulated, and pre-written drafts stand in for a live AI.

**Film:** Visit Home, Brief, Queue, Find, Dashboard, Audit, Doorway in that order, about 3s each. Load the 32 demo posts in Find BEFORE this shot, in a warm-up, so Find isn't empty. Scroll smoothly and never faster than a viewer can read the page title.

**Camera:** Start on a full frame so the real app is recognisable. Then push in gently (up to 115%) on one area per page.

**Graphics:** A 7-part tab strip at the bottom highlights the current page. Keep the app's 'all couples are synthetic' line visible on Home.

**On screen:** Decide · Approve · Reach · Measure · Explain · Welcome the partner · Simulated couples. Drafts by a pre-written stand-in, not a live AI model

## 0:36.5–0:51 · Step 1: Understand every couple

> Step one. Events arrive late, duplicated or incomplete. Before, a messy stream. After, one clear status per couple. If our baseline drifts more than three points from the case, the demo does not start.

| Before | After |
|---|---|
| A file of simulated events, some duplicate, late or incomplete | One clear status per couple, such as SHARED |

**Film:** Terminal (PowerShell, prompt '$ '): start the main take with the demo command and hold on the calibration table ('ok' on all four rows). After the first pause, open http://127.0.0.1:8000/places/plc_aanya_rohan (formatted JSON) while she is waiting, and frame "stage": "SHARED". Film the JSON in step with the demo and edit it in here.

**Camera:** Locked-off terminal, then a slow 4% push onto the calibration rows. Cut to the JSON with 'stage' on the left third.

**Graphics:** Underline each 'ok' as the viewer reaches it. Highlight the real stage value with a butter box. Don't retype it.

**On screen:** STEP 1 · Understand · Baseline within 3 points of the case

## 0:51–1:10 · Step 2: Spot the moment

> Step two. Spot the moment. Meera built a room, but never shared the invite. Before, nobody follows up. After, a draft is ready, with a message and a picture of the empty seat. It goes to Meera, never to her partner, who has not joined.

| Before | After |
|---|---|
| Stage BUILT, invite never shared | A draft, message to share and room card are ready for Meera |

**Film:** Main take, first pause: plc_never_shared, S0. Hold on 'Why now', the draft, then the room card. Keep 'To the inviter' readable. Show "stage": "BUILT" and "shared_at": null from its JSON as the 'before' picture.

**Camera:** A three-point move: 'Why now', 'To the inviter', room card. Ease in and out, about 0.8s per move.

**Graphics:** Draw a thin terracotta line from 'Why now' to the draft. Never cover the app's text.

**On screen:** STEP 2 · Spot the moment · Goes to Meera, never to a partner who hasn't joined

## 1:10–1:29 · Step 3: Protect the brand

> Step three. Protect the brand. Aanya and Rohan are fictional, and we planted a bad first draft. Before: unlock premium engagement features. The guard blocks it. After, a warm rewrite that passes. Her name is added on our own computer, never in the AI prompt.

| Before | After |
|---|---|
| Rejected: 'Unlock premium engagement features now!!' | A warm rewrite, with 'Passed the guard · ... · rewritten 1x' |

**Film:** Main take, second pause: plc_aanya_rohan, S1. Record the rejected draft, the scores and the approved draft in the same real page. Scroll between them.

**Camera:** Start low on the rejected text, then make one smooth scroll up to the passed draft.

**Graphics:** Split screen using two crops of the SAME take: rejected on the left, passed on the right. Put a hard-edged stamp beside each, never on top of the text. Label the left 'Planned bad draft'.

**On screen:** STEP 3 · Protect the brand · Planned bad draft · Aanya and Rohan are fictional

## 1:29–1:41 · Step 4: The founder decides

> Step four. The founder decides, with one key. Before, waiting for approval. The rules are checked again. After, sent, to a mock outbox. Without approval, nothing goes out.

| Before | After |
|---|---|
| S0 to the inviter · pending | S0 to the inviter · sent |

**Film:** Use the same S0 message as Step 2. Before pressing A, open Audit in tab 2, enter plc_never_shared under 'Or any place ID' and frame 'S0 to the inviter · pending'. Return to Queue, click an empty area and press A. Then reload Audit, enter the place ID again and frame 'S0 to the inviter · sent'. Record this in the main take; it happens before Step 3, so edit it in here.

**Camera:** Keep both Audit crops exactly the same size and position, so only the status changes.

**Graphics:** At the logged time of the real key press, show a pixel 'A' keycap for 0.6s. Then wipe between the two matching Audit frames. Label it 'Same message as Step 2'.

**On screen:** STEP 4 · Founder approves · Same message as Step 2 · Mock outbox: no real email is sent

## 1:41–2:01 · Step 5: Respect people

> Step five. Respect people. Zoya has not agreed to emails, so she gets a card in the app. Ishaan is in Delhi, Tara in Toronto. It is past three a.m. in Delhi, so we wait for seven thirty in the evening there, nine in the morning in Toronto.

| Before | After |
|---|---|
| Zoya: no consent. Ishaan: past 3 a.m. in Delhi | Zoya gets an in-app card. Ishaan and Tara's message waits for 19:30 Delhi / 09:00 Toronto |

**Film:** Main take: plc_no_consent S1 (frame 'in-app'), then plc_delhi_toronto W1 (frame both send times and 'held for quiet hours or the daily limit'). Approve each only after it's been held on screen for 3s. If Zoya's S1 appears before Aanya's, use whichever order is real.

**Camera:** Push in on 'in-app'. Then frame Ishaan's and Tara's send times together, scrolling if needed.

**Graphics:** Two pixel clocks move from '~03:20 Delhi / ~16:50 Toronto' to '19:30 / 09:00'. Take the first pair from the paused clock in evidence.json and the second pair from the app.

**On screen:** STEP 5 · Respect people · No consent: in-app card · 19:30 Delhi = 09:00 Toronto

## 2:01–2:17 · Step 6: The second seat

> Step six. The second seat. Before, invited, and still waiting. After, Rohan has joined. The reminders stop, and their first-week plan begins. To be clear, this replay is scripted. He did not join because of our message.

| Before | After |
|---|---|
| Stage SHARED, joined_at null | Stage SEATED, joined_at filled, first-week draft ready |

**Film:** Reuse the Step 1 JSON for 'before' (stage SHARED, joined_at null). At the plc_aanya_rohan W1 pause, BEFORE pressing A, reload the same JSON for 'after' (stage SEATED, joined_at filled). Then show the live W1 draft. Approve the Delhi/Toronto W2 if it appears first, and cut it.

**Camera:** Use matching crops of the two JSON pages, then cut to W1.

**Graphics:** Wipe from SHARED to SEATED. In a small picture-in-picture, a second pixel character fades onto the couch. Label it 'Illustration'. Keep 'Scripted replay' on screen for the whole scene.

**On screen:** STEP 6 · The second seat · Scripted replay: not caused by our message · Aanya and Rohan are fictional

## 2:17–2:35.5 · Step 7: Earn at the right moment, or stay quiet

> Step seven. Earn at the right moment, and know when to stay quiet. Nina and Leo used their free movie nights, so they get one clear offer. This couple already has Plus, so no offer. This one is in our holdout, so no nudge.

| Before | After |
|---|---|
| Nina and Leo hit the movie_nights limit. Two other couples reach a trigger | One offer to both, with price and refund. The other two get nothing, with a reason logged |

**Film:** Main take: plc_movie_limit K1, sent to both partners. Frame 'Why now', the price, the refund and 'One of you pays, you both get it'. Zoya's S2 and the quiet couple's K3 may come first; approve them in real time and cut them. Then search Audit for plc_already_plus (K1, suppressed_already_plus) and plc_holdout (S1, held_out).

**Camera:** Move from 'Why now' to the price and refund, then hold. Use the same crop for both Audit results. Make each reason code at least 48px tall in the final video.

**Graphics:** Butter highlight on each reason code as it's mentioned. The word 'Quiet' appears without any sound. No flashing or urgency on the offer.

**On screen:** STEP 7 · Earn, or stay quiet · Sent to both partners · suppressed_already_plus · held_out

## 2:35.5–3:01.5 · Step 8: Open a better door (the differentiator)

> Step eight. Open a better door. In our simulation, most empty rooms did send the invite. The partner just never came in. Before, they land on a sign-in wall. No name, no room, no plan. After, our page says Aanya saved them a seat, shows the room, and suggests Friday night in their own time zone. We still never message the partner.

| Before | After |
|---|---|
| Page A: 'Sign in to take your seat.' No name, no room, no plan | Page C: 'Aanya saved you a seat.' The room, a first night in their time zone, a peek link |

**Film:** Take 'tour_doorway_dashboard_brief'. First, 2s on the Brief or Dashboard line that shows invites 'never sent' vs 'sent but not joined' (log both numbers in evidence.json; if 'never sent' is larger, stop and tell the user, because the first two sentences would be false). Then the Doorway page with 'Aanya (plc_aanya_rohan)': tab 'A · Today' (hold), tab 'C · Peek and plan' (hold on the heading, the room, then scroll to the plan box with 'That's ... where you are'), then scroll down to the link preview card.

**Camera:** Frame the phone-sized page large and centred. Match the crop of A and C so they line up. Slow scroll on C, one move at a time.

**Graphics:** Before/after wipe from page A to page C at the same crop. Under A, the label 'Page A: today's wording, rebuilt as our control'. Under C, 'Page C: our proposal'. A small note: 'Time zone worked out in the partner's own browser'.

**On screen:** STEP 8 · Open a better door · Page A: today's wording, rebuilt as our control · Page C: our proposal · We never message the partner · Aanya is fictional

## 3:01.5–3:19.5 · Reach new couples

> How do we reach new couples? Thirty-two invented posts go in. Eleven with risk flags, like distress or a possible minor, are hidden. Good fits get a helpful draft that says who is building Soultied. The founder posts by hand. No automated Reddit.

| Before | After |
|---|---|
| Find before the posts are loaded | 11 posts hidden and reply drafts ready |

**Film:** Film a fresh Find page: click 'Load the 32 demo posts (invented)' live, then show the hidden-post counts, open one 'watch together' reply and hold on its disclosure. Don't click 'Search Bluesky now' or 'I posted this'. Don't film this in the main take: use a demo restarted for this shot.

**Camera:** Follow the cursor into the click, push to the counts, then hold on 'I'm building Soultied, so I'm biased.'

**Graphics:** A counter built from evidence.json: 32 posts, 11 hidden. If the real counts differ, show the real ones and tell the user, because the voiceover says eleven.

**On screen:** FIND · Help first · Invented demo posts · Posted by hand. No automated Reddit

## 3:19.5–3:27.5 · When the AI fails

> And if the AI fails? Labelled, hand-written templates take over. The founder still approves every one.

| Before | After |
|---|---|
| AI stand-in switched off for the test (LLM_DOWN=1) | A labelled template is ready for approval |

**Film:** Separate take: stop the first demo, run the ai_down command, and frame 'Hand-written template (reason: llm_error)' under the first draft.

**Camera:** Locked shot with one small push onto the label.

**Graphics:** Lower the colour saturation for 0.5s, then bring it back as the template appears. Don't use glitch effects over the app.

**On screen:** Planned failure test: LLM_DOWN=1 · Separate take

## 3:27.5–3:43.5 · The simulated impact

> Now the numbers, and these are simulated. Over eight weeks, nudges alone lift whole couples from two hundred seventy-two to three hundred thirty-three. Add the partner page, and it is three hundred fifty-six.

| Before | After |
|---|---|
| Machine off: 272 whole couples, 42.4% second seat | Nudges + partner page: 356 whole couples, 48.7% second seat |

**Film:** Film the Dashboard's 'Simulated impact' table for at least 5s, with the rows 'Baseline (machine off)', 'Expected' and 'Expected, plus partner page C' readable. Finish on one simple chart made from out/impact.csv. Never show the numbers without the word 'Simulated'.

**Camera:** Start on the real table, then hold still on the chart. Never move while a number is being read.

**Graphics:** Three bars that start at zero: 272 (starlight), 333 (cocoa), 356 (terracotta), labelled 'Machine off', 'Nudges', 'Nudges + page'. Below: 'Rooms with a second person: 42.4% to 48.7%' with the arrow drawn as a shape.

**On screen:** SIMULATED · 8 weeks · stated assumptions · Plus couples: 20.0 to 29.2 (simulated)

## 3:43.5–4:04 · A test that tells the truth

> But nobody has published how much a better invite page helps, so we test it. At Soultied's traffic, a small gain may take more than eight weeks to prove. So: the new page for eighty percent of invites, today's page for twenty, and roll back if the alarm fires.

**Film:** Dashboard, 'Partner page test (simulated)': hold on the table (rows 'It changes nothing' to 'It helps a lot'), then the week-by-week table. Take every number shown from the live page into evidence.json.

**Camera:** One slow push onto the 'Test says ship' column, then hold.

**Graphics:** Butter box around the 'It helps some' row (40%). A small label: 'The page's effect is our assumption, not a measurement'. Then '80% new page · 20% today's page · rollback alarm'.

**On screen:** SIMULATED test of the test · The page's effect is our assumption, not a measurement · 80% new page · 20% today's page · rollback alarm

## 4:04–4:23 · The founder's Monday brief

> A dashboard shows numbers. The Monday brief says what to do, in fifteen minutes. Biggest leak first, where to spend the Find hour, and a Stop if withdrawals or costs cross a limit. About twelve hundred and fifty rupees a month to run.

**Film:** Brief page: hold on the headline and leak line, scroll slowly to decision 1 (the 'Do · 1' chip), then to 'Safety and cost checks' with all rows 'OK'.

**Camera:** One move at a time: headline, decision 1, checks table. Hold each for at least 2.5s.

**Graphics:** A thin terracotta underline under 'Ship the new partner page' and under the checks table. A small label: 'No names, emails or user IDs in the brief'.

**On screen:** Monday brief · about 15 minutes · About Rs 1,250 a month (month 1: up to Rs 1,950; cap Rs 4,000) · 2.75 founder hours a week is a target

## 4:23–4:39.5 · The honest part, and the ask

> Let me be straight with you. Live AI, Bluesky and real email are not tested. Automatic sending is not built. The partner page's effect is our assumption. So our ask: a small, real pilot, with a proper control group.

**Film:** A simple text scene over a blurred, slowed-down Dashboard or Brief recording. Don't make it look like a slide.

**Camera:** Very slow pull-back. Give the words room.

**Graphics:** Four short lines appear one at a time as they're spoken. The ask appears last, and larger.

**On screen:** Not tested live: AI, Bluesky, email · Auto-send isn't built · The page's effect is an assumption · Our ask: a small, real pilot with a control group

## 4:39.5–4:49 · Two seats, one room

> AI for the words. Rules for the trust. A founder for the final call. Two seats. One room.

**Film:** Return to the opening room with its empty seat. Add a short title card. The only logo-like element is the word Soultied in Pixelify Sans.

**Camera:** Reverse the opening push-in and settle.

**Graphics:** The empty seat glows once. Don't show a second person arriving, because that could look like a real result. Hold the last frame for 2s.

**On screen:** Two seats, one room · Simulated demo. Aanya and Rohan are fictional · Voice: AI-generated

## Please don't say

That the results are real, that Aanya and Rohan are real, that the partner page's effect is measured, that Soultied hosts the new page, that live AI, Bluesky or email were tested, that automatic sending (Tier B) is built, or that a nudge made Rohan join.

## Before you submit (due 2 Dec, 12:00 PM IST)

- [ ] Watch the whole video with sound. It's 5:00 or shorter, and you've checked every claim
- [ ] The link opens in a private window **without signing in**
- [ ] You're allowed to use the voice in this video, and it's labelled 'Voice: AI-generated'
- [ ] `docs/deck.pdf` has 10 slides or fewer. Add your team name if Unstop asks for it
- [ ] `docs/run_sheet.pdf` is one page
- [ ] `.venv\Scripts\python -m pytest` passes, then `.venv\Scripts\python -m scripts.export_zip` creates the final zip. Attach the zip
- [ ] All user data is made up or public, and nobody was contacted without approval
- [ ] Submit early, because late entries aren't judged
