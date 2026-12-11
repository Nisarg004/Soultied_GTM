from __future__ import annotations

import csv
import json

import altair as alt
import streamlit as st

from console.ui import SOURCES, clock_bar, note, now, setup
from find.allocator import allocate
from gtm import config
from gtm.config import brand, settings
from gtm.keep import referral_stats, renewal_stats
from gtm.metrics import Arm, dashboard
from gtm.state import load_states

conn = setup("Dashboard")
PALETTE = brand()["palette"]


def percent(value: float | None) -> str:
    return "not enough data" if value is None else f"{value:.1%}"


def rate(arm: Arm) -> str:
    return f"{percent(arm.rate)} ({arm.seated} of {arm.n})" if arm.n else "no couples yet"


@st.fragment(run_every=settings()["dashboard"]["refresh_seconds"])
def live() -> None:
    clock_bar(conn)
    d = dashboard(conn, now(conn))
    hours = settings()["dashboard"]["seat_window_hours"]

    st.subheader("Whole couples per week")
    st.caption("Both seats filled within 7 days, and both back in week 2. Grouped by the week the room was built.")
    done = [w for w in d.weeks if w.complete and w.built >= settings()["dashboard"]["min_sample"]]
    if done:
        bars = alt.Chart(alt.Data(values=[{"week": f"{w.week:%d %b}", "whole": w.whole} for w in done])).encode(
            x=alt.X("week:N", sort=None, title="Week built", axis=alt.Axis(labelAngle=0)),
            y=alt.Y("whole:Q", title="Whole couples"), tooltip=["week:N", "whole:Q"])
        chart = bars.mark_bar(color=PALETTE["terracotta"], size=36) + bars.mark_text(
            dy=-9, color=PALETTE["ink"], font=brand()["body_font"], fontSize=15).encode(text="whole:Q")
        st.altair_chart(chart.properties(height=240, background=PALETTE["paper_light"]).configure(
            font=brand()["body_font"]).configure_axis(
            labelColor=PALETTE["ink"], titleColor=PALETTE["ink"], gridColor=PALETTE["paper"]), theme=None)
    else:
        st.info("No week has finished its second week yet.")
    waiting = len(d.weeks) - len(done)
    if waiting:
        st.caption(f"Not shown: {waiting} weeks that are still running or have too few couples.")

    a, b, c = st.columns(3)
    a.metric("Couples back in week 2", percent(d.week2_rate))
    plus = d.plus_per_100_week2
    b.metric("Plus per 100 week-2 couples", "not enough data" if plus is None else f"{plus:.1f}",
             help="Only counts couples who have had 30 days since their second seat was filled.")
    c.metric("Consent withdrawals (keep low)", d.withdrawals)

    st.subheader(f"Seats filled within {hours} hours")
    left, right = st.columns(2)
    left.metric("Got Seat nudges", rate(d.treated))
    right.metric("10% holdout, no nudges", rate(d.holdout))
    if d.lift is None:
        note("Both groups need at least 30 couples built since the machine started, each with a full "
             f"{hours} hours, before we show a lift.")
    else:
        note(f"Difference: {d.lift.points:+.1f} points (95% interval {d.lift.low:+.1f} to {d.lift.high:+.1f}).")
    st.caption("The replay follows a script and can't react to nudges, so expect a difference near zero here. "
               "The simulated lift is below, under Simulated impact.")

    st.subheader("Where couples are")
    f = d.funnel
    st.dataframe([
        {"Step": "Rooms built", "Couples": f["built"]},
        {"Step": "Leak 1a: invite never shared", "Couples": f["never_shared"]},
        {"Step": "Leak 1b: shared, partner hasn't joined", "Couples": f["shared_not_joined"]},
        {"Step": "Second seat within 7 days", "Couples": f["seated"]},
        {"Step": "Both back in week 2", "Couples": f["week2"]},
        {"Step": "Started Plus", "Couples": f["plus"]},
    ], hide_index=True)
    late = f["built"] - f["never_shared"] - f["shared_not_joined"] - f["seated"]
    st.caption(f"Another {late} couples joined after 7 days, so they aren't counted as seated.")

    st.subheader("Where to spend Find time")
    st.dataframe([
        {"Source": SOURCES.get(r.source, r.source), "Second-seat rate": f"{r.seat_rate:.0%}",
         "Likely range": f"{r.low:.0%} to {r.high:.0%}", "Whole couples per hour": round(r.whole_per_hour, 2),
         "Minutes next week": r.minutes}
        for r in allocate({s: (arm.seated, arm.n) for s, arm in d.by_source.items()}, d.week2_rate)
    ], hide_index=True)
    st.caption("Sign-ups per founder hour are assumptions until you've logged enough Find sessions.")

    st.subheader("Keep and grow")
    states = list(load_states(conn).values())
    renewals = renewal_stats(states, now(conn))
    left, right = st.columns(2)
    left.metric("Renewed after a reminder", f"{renewals.renewed} of {renewals.reminded}",
                help="Counted once the end date in the reminder has passed.")
    right.metric("Referred rooms with both seats filled", rate(referral_stats(states)))

    st.subheader("Running the machine")
    a, b, c, e = st.columns(4)
    a.metric("Founder minutes", f"{sum(d.founder_minutes.values()):.0f}",
             help="Review time comes from your clicks. Find time is what you log.")
    b.metric("AI cost so far", f"₹{d.llm_cost_inr:,.2f}")
    c.metric("Drafts that passed first time", percent(d.guard_first_try))
    e.metric("Template fallbacks", d.fallbacks)


def impact() -> None:
    st.subheader("Simulated impact")
    path = config.OUT / "impact.csv"
    if not path.exists():
        st.info("Run `make impact` to create this table.")
        return
    note("Simulated couples and stated assumptions, not real results. The charts are in out/charts.")
    with path.open(encoding="utf-8") as file:
        st.dataframe(list(csv.DictReader(file)), hide_index=True)


def doorway_test() -> None:
    st.subheader("Partner page test (simulated)")
    path = config.OUT / "doorway.json"
    if not path.exists():
        st.info("Run `make doorway` to create this table.")
        return
    data = json.loads(path.read_text(encoding="utf-8"))
    a, c = data["control"], data["arms"][-1]
    note(f"Page {a} is what a partner sees today. Page {c} is our proposal. We read the test every week on one measure: "
         f"of the invites that went out, how many partners took the seat within 72 hours. "
         f"Simulated at about {data['invites_per_week']:.0f} invites a week, so the readout can say how fast it would answer.")
    labels = {"none": "It changes nothing", "pessimistic": "It helps a little", "expected": "It helps some",
              "optimistic": "It helps a lot"}
    rows = []
    for name, s in data["scenarios"].items():
        rows.append({
            "If the new page really…": labels[name],
            f"Joined in 72h, page {a} → {c}": f"{s['true_rate'][a]:.0%} → {s['true_rate'][c]:.0%}",
            "Test says ship": f"{s['calls']['ship']:.0%}", "Says drop": f"{s['calls']['drop']:.0%}",
            "Still undecided": f"{s['calls']['keep_testing'] + s['calls']['not_enough']:.0%}",
            "Median week it decides": s["median_decision_week"] if s["median_decision_week"] else "-",
        })
    st.dataframe(rows, hide_index=True)
    st.caption("Out of 8 simulated weeks. A small lift often can't be settled in 8 weeks at this traffic, "
               "which is why the plan is to ship page C, keep a small share on page A, and let the readout "
               "raise a rollback alarm if C is clearly worse.")
    st.markdown("**One simulated run, week by week**")
    st.dataframe([{
        "Week": w["week"], f"Finished invites, page {a}": w["counts"][a]["n"], f"Page {c}": w["counts"][c]["n"],
        f"Joined in 72h, page {a}": f"{w['counts'][a]['joined'] / max(1, w['counts'][a]['n']):.0%}",
        f"Page {c}": f"{w['counts'][c]['joined'] / max(1, w['counts'][c]['n']):.0%}",
        f"Chance {c} beats {a}": "-" if w["p"] is None else f"{w['p']:.0%}", "Call": w["call"].replace("_", " "),
    } for w in data["example"]], hide_index=True)


live()
doorway_test()
impact()
