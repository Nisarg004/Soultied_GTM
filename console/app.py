"""Soultied founder console. Run: PYTHONPATH=. .venv/bin/streamlit run console/app.py"""
from __future__ import annotations

import streamlit as st

from console.ui import clock_bar, note, setup
from gtm.review import queue

conn = setup("Two seats, one room")
clock_bar(conn)
note("The machine drafts and you decide. Nothing is sent or posted without your approval.")

waiting = queue(conn)
left, right = st.columns(2)
left.metric("Moments waiting for you", len(waiting))
right.metric("Kinds of message", len({g.trigger for g in waiting}))

st.page_link("pages/6_Brief.py", label="Monday brief: this week's decisions, about 15 minutes")
st.page_link("pages/1_Queue.py", label="Open the queue: about 10 minutes a day")
st.page_link("pages/2_Find.py", label="Find: your weekly session, about 60 minutes")
st.page_link("pages/3_Dashboard.py", label="Dashboard: whole couples, not sign-ups")
st.page_link("pages/4_Audit.py", label="Audit: every decision and why")
st.page_link("pages/5_Doorway.py", label="Doorway: what your partner sees before they say yes")
