# Run sheet

**One founder, about 2.75 hours a week.** The machine drafts, and you approve everything.

| When | What happens | Your time |
|---|---|---|
| Monday | **Brief:** read `make brief` (or the Brief page). Act on the decisions in order; a Stop comes first | 15 min |
| Every hour | Cron scans for new moments, drafts messages, and sends approved ones in their windows | 0 |
| Daily, 21:00 IST | **Queue:** read each different text once, then approve in batches | 10 min (70 a week) |
| Weekly | **Find:** paste in posts, edit replies, post them by hand, log your time | 60 min |
| Weekly | **Calendar:** review 3 posts, check the dates, post them by hand | 20 min |

At the case's volume, expect about **130 moments a day**. Batching by text makes 10 minutes realistic. That's a target, not a measurement, so check the dashboard.

**What you approve.** *Tier A (now):* everything. Public replies and posts are always edited and posted by hand. *Tier B (later, not built):* approve a template once, then S0–S3, W1–W5 and K2 send automatically to people who've agreed. In our simulation, sending on time **doubles the Seat lift** (from +3.2 to +6.2 points).

**The partner page** (no messages, so no approval). Show page C to 80% of invites and today's page A to 20%. Each week the readout says *ship*, *drop*, *keep testing* or *not enough*. **If it raises the rollback alarm (C looks 10+ points worse), switch everyone back to A.** A small gain can take longer than 8 weeks to prove at this traffic; that's expected.

**Check every week:** whole couples, the 72-hour seat rate (nudged vs holdout), and consent withdrawals. **If withdrawals rise, stop approving Seat nudges.** The brief checks this for you. A 10% holdout can't prove a lift this small within months. To find out sooner, use 50% for about 12 weeks (with Tier B), then go back to 10%.

| Monthly cost (cap ₹4,000) | Estimate | Based on |
|---|---|---|
| Claude, normal month | ₹150 | About 60 Find drafts at about $0.03 each |
| Claude, extra in month 1 | up to ₹700 | One draft for each of up to 260 trigger, country, source and channel combinations |
| Email (Amazon SES) | under ₹100 | About 5,000 emails at $0.10–0.16 per 1,000 |
| Small server | up to ₹1,000 | Allowance: prices vary, so check first. ₹0 on an always-on laptop |
| Partner page and link card | ₹0 | Static files on Soultied's own site; no AI |
| **Total** | **about ₹1,250 (month 1: up to ₹1,950)** | $1 = ₹80, as in the case. Excludes tax and founder time |

Month 1 can go over the plan's ₹1,500 target, but stays under the ₹4,000 cap. Prices were checked on 1 Dec 2026, so check again before you pay.

**What breaks first at 10x**
1. **The approval queue** (about 1,300 moments a day): build Tier B.
2. **Email delivery:** set up a sending domain with SPF, DKIM and DMARC, then increase volume slowly.
3. **The database:** SQLite handles one write at a time, so move to Postgres.
4. **Bluesky rate limits:** retry more slowly and rotate searches.

AI cost isn't on this list, because message copy is reused across couples. The partner page test gets *faster* at 10x: ten times the invites settles a small gain in weeks, not months.

**If something goes wrong:** *AI down:* labelled templates are used, and you still approve them. *Bad copy:* reject it for its wording (for example "off brand" or "unclear"), and that text is never used again. *Need to stop everything:* stop cron **and don't approve anything**, because approving sends messages that are due. *Message marked failed or stuck on "sending":* check whether it arrived before sending it by hand. It won't retry, so nobody gets it twice.
