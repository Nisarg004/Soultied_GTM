# Plan v2: from "a nudge machine" to "a machine that wins the partner"

Written 2 Dec 2026, 02:10 IST. Submission is due 12:00 PM IST the same day. Everything below is simulated or public; nothing here contacts a real person.

## What research changed

| Finding | Source | What it means for us |
|---|---|---|
| The partner's first screen on soultied.app is "Sign in with Google to take your seat." It has no inviter name, no room preview and no plan. | Read live on soultied.app, 2 Dec 2026 | v1 only equips the *inviter*. Case question 2 ("what does a partner see before they say yes?") is unanswered. |
| In a real couples app, cutting the *first* partner's onboarding 28 to 19 steps left partner-joined flat (31.3% vs 32.0%). | RevenueCat, Everlove A/B test, 19 Nov 2026 | Better reminders to the inviter will not be enough. The partner's side is the lever. |
| Couples where both partners are in convert about 2x. | Same source | Seat is worth fixing, and it should be measured as whole couples. |
| If-then plans ("Friday 9pm, we watch episode 1") raise follow-through, d = 0.65 over 94 tests. | Gollwitzer & Sheeran 2006 meta-analysis | Put a specific night inside the invite. |
| WhatsApp reads Open Graph tags (title, description, absolute image URL, image under 600 KB, 300 px or wider) for link previews. | Meta developer docs | The invite link can arrive as a pixel room card, not a bare URL. |
| **No public benchmark** exists for two-person invite acceptance, or for what a rich preview adds to it. | Searched; none found | We must not invent one. We ship the change as a measured A/B test with a day-7 readout. |

## The three differentiators

1. **Partner Doorway.** A partner-facing invite page that says who invited them, shows the room, proposes a night in *their own* time zone, adapts to phone vs laptop, and asks for nothing before showing value. Three variants: A (today's sign-in wall, as the control), B (plan), C (peek + plan). Plus a pixel share card for link previews. Built as working HTML Soultied can host, because the case allows recommending invite changes.
2. **Day-7 Proof Kit.** The case asks "how will you know it's working by day 7, not day 70?" v1's honest answer was "117 weeks". The Proof Kit measures the doorway variants on the 72-hour seat rate with a Bayesian readout, a stop rule and a power table, so the founder gets a real decision in weeks and knows what the data can't say.
3. **Founder Monday Brief.** One page, 15 minutes, a few decisions ranked by value per founder minute (ship which doorway, where to spend the Find hour, what to ask Soultied's developers for, is anything unsafe). A dashboard shows numbers; the brief says what to do.

## Build order (each step finishes with passing tests)

1. Doorway generator, share card, console preview, tests.
2. Simulator doorway effect (labelled assumptions, baseline still calibrates), experiment readout, dashboard section, tests.
3. Brief generator, console page, tests.
4. Windows run script, README, deck (10 slides), run sheet (one page), video script.
5. Full test run, demo run from a clean clone, case checklist, zip.

## Stretch, only if time remains

- Tier B (approve a template once, auto-send in the window, 5% audit sample), off by default.
- Watch-party-first on-ramp for Search visitors (38% seat rate; the extension needs no room).

## Honest limits to state in the deck

- The doorway's effect size is an assumption, not a measurement. That is the reason for the A/B test.
- Soultied would have to host the page and add `meta.invite_variant` to events. We deliver both as code and a one-page integration note.
- Nothing has been tested with real users, a live AI, Bluesky or real email.
