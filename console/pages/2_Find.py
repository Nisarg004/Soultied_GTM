from __future__ import annotations

import streamlit as st

from console.ui import SOURCES, clock_bar, note, now, setup
from find.service import (
    add_posts, calendar_drafts, fixture_posts, gap_briefs, hidden_counts, mark, purge, ready_posts,
)
from find.sources.bluesky import search_live
from find.sources.clipper import clip
from gtm.config import settings
from gtm.llm.base import LLMError, Provider, get_provider
from gtm.review import log_action

conn = setup("Find")
clock_bar(conn)
at = now(conn)
if purge(conn, at):
    st.toast(f"Deleted posts older than {settings()['find']['retention_days']} days")
note("The machine finds, scores and drafts. <b>You post by hand.</b> It can't post anywhere, "
     "and it never opens Reddit: you paste those posts in yourself.")


def provider() -> Provider | None:
    try:
        return get_provider()
    except LLMError as exc:
        st.error(str(exc))
        return None


replies, calendar, gaps, log = st.tabs(["Replies", "Content calendar", "Page gaps", "Log my time"])

with replies:
    left, right = st.columns(2)
    if left.button("Load the 32 demo posts (invented)", width="stretch") and (p := provider()):
        st.success(f"Added {add_posts(conn, p, fixture_posts(), at)} posts.")
    if right.button("Search Bluesky now", width="stretch") and (p := provider()):
        found = search_live()
        if found:
            st.success(f"Found {len(found)} posts, {add_posts(conn, p, found, at)} of them new.")
        else:
            st.warning("Bluesky returned nothing. If search needs a login, add an app password to .env.")
    with st.expander("Add a post you read (Reddit, Quora, Discord...)"):
        with st.form("clip", clear_on_submit=True):
            url = st.text_input("Link to the post")
            text = st.text_area("What the post says. Names and handles are removed before it's saved, "
                                "but please take out any you spot.")
            allowed = st.checkbox("I've checked this community's rules, and they allow replies like this")
            if st.form_submit_button("Score it") and (p := provider()):
                try:
                    added = add_posts(conn, p, [clip(url, text, allowed)], at)
                except ValueError as exc:
                    st.error(str(exc))
                else:
                    st.success("Added. If it isn't below, it was hidden for a risk or wasn't a good fit." if added
                               else "You've already added this post.")
    hidden = hidden_counts(conn)
    if hidden:
        st.warning("Hidden, with no reply drafted: " + " · ".join(
            f"{flag.replace('_', ' ')} {count}" for flag, count in sorted(hidden.items())))
    ready = ready_posts(conn)
    if not ready:
        st.info("No posts are waiting. Load the demo posts to see how this works.")
    for post in ready:
        tag = "Invented demo post" if post.is_fixture else SOURCES.get(post.source, post.source)
        s = post.score
        with st.expander(f"Fit {s.fit}/10 · {s.moment.replace('_', ' ')} · {tag}", expanded=post is ready[0]):
            st.caption(f"The post, with personal details removed · urgency: {s.urgency}")
            st.text(post.text)
            st.caption("Reply draft. Put it in your own words, then post it by hand.")
            st.code(post.reply, language=None, wrap_lines=True)
            a, b, c = st.columns(3)
            if not post.is_fixture:
                a.link_button("Open the post", post.url, width="stretch")
            b.button("I posted this", key=f"posted_{post.id}", width="stretch",
                     on_click=mark, args=(conn, post.draft_id, "posted_by_hand"))
            c.button("Skip", key=f"skip_{post.id}", width="stretch",
                     on_click=mark, args=(conn, post.draft_id, "skipped"))

with calendar:
    st.caption("Three posts a week for three weeks. You can edit the season dates in config/moments.yaml.")
    if p := provider():
        for draft in calendar_drafts(conn, p, at.date(), at):
            with st.expander(f"{draft.day:%a %d %b} · {draft.format} · {draft.copy_.title}"):
                for line in draft.copy_.script:
                    st.text(line)
                st.caption("Caption")
                st.code(f"{draft.copy_.caption}\n\n{draft.label}", language=None, wrap_lines=True)
                st.caption(f"Written by: {draft.made_by}. Turn on the platform's AI label if it has one.")

with gaps:
    st.caption("Made-up Search Console data. Every service already has its own page, so these are the questions "
               "those pages don't answer.")
    if p := provider():
        for brief in gap_briefs(conn, p, at):
            gap = brief.gap
            with st.expander(f"{brief.brief.title} · {gap.missed:,} searches without a click"):
                st.text("Searches: " + ", ".join(gap.queries))
                for i, section in enumerate(brief.brief.sections, start=1):
                    st.text(f"{i}. {section}")
                st.caption(f"Before you publish: {brief.brief.honest_note}")

with log:
    st.caption("Log each Find session, so the dashboard can show your total time.")
    with st.form("time", clear_on_submit=True):
        channel = st.selectbox("Channel", list(SOURCES), format_func=SOURCES.__getitem__)
        minutes = st.number_input("Minutes", min_value=1, max_value=600, value=20)
        if st.form_submit_button("Log it"):
            log_action(conn, "find_session", minutes=float(minutes), channel=channel)
            st.success("Logged.")
