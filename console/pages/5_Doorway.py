from __future__ import annotations

import streamlit as st
import streamlit.components.v1 as components

from console.ui import clock_bar, note, now, setup
from doorway.build import ZONES, demo_couples
from doorway.page import copy, proposed_night, render
from doorway.share_card import render_share_card
from gtm import config
from gtm.config import settings

conn = setup("Doorway")
clock_bar(conn)
note("What your partner sees when they tap the invite link. <b>Today</b> is read from soultied.app. "
     "<b>Plan</b> and <b>Peek and plan</b> are our proposals, built so Soultied can host them. "
     "They are shown for fictional couples only.")

couples = {c["place_id"]: c for c in demo_couples()}
choice = st.selectbox("Demo couple", list(couples), format_func=lambda p: f"{couples[p]['profiles'][0]['name']} ({p})")
inviter = couples[choice]["profiles"][0]
night = proposed_night(now(conn), ZONES[choice])
words = copy()["variants"]

variants = settings()["doorway"]["variants"]
tabs = st.tabs([f"{v} · {words[v]['label']}" for v in variants])
for tab, variant in zip(tabs, variants):
    with tab:
        st.caption(words[variant]["summary"])
        page = render(variant, name=inviter["name"], colourway=inviter["colourway"],
                      invite_url="https://soultied.app/join/demo", night=night, draft_id=f"doorway-{choice}")
        phone, _ = st.columns([5, 4])   # about a phone's width, so it reads as the partner would see it
        with phone:
            components.html(page, height=900, scrolling=True)

st.subheader("The link preview")
st.caption("In chat apps the link arrives with this picture beside it, so it reads as a person's invite, not a bare URL. "
           "Soultied would host this image and the page. WhatsApp's limit is 600 KB; this one is far smaller.")
card = render_share_card(inviter["name"], inviter["colourway"], config.OUT / "doorways" / choice, "card")
st.image(str(card), width=520)

st.subheader("What Soultied would need to do")
st.markdown(
    "1. Host the page at the invite link and the card at the image link, and show the inviter's first name.\n"
    "2. Put the variant (`A`, `B` or `C`) in the invite link, which our link already does as `v=`.\n"
    "3. Add `meta.invite_variant` to the `invite_shared` and `partner_joined` events, so the readout can compare them.")
