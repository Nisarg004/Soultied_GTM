"""Shared console pieces: the brand styling, the database, the clock bar and the labels."""
from __future__ import annotations

import base64
import sqlite3
from datetime import datetime
from zoneinfo import ZoneInfo

import streamlit as st

from gtm.clock import SharedClock
from gtm.config import ROOT, brand, load_env, settings
from gtm.db import connect

LABELS = {
    "S0": "S0 · Invite not sent yet", "S1": "S1 · Invite waiting 6 hours", "S2": "S2 · Try a watch party",
    "S3": "S3 · Last reminder", "W1": "W1 · First letter", "W2": "W2 · First game",
    "W3": "W3 · First movie night", "W4": "W4 · Light the fire", "W5": "W5 · Week-one recap",
    "K1": "K1 · Plus offer", "K2": "K2 · Plus is ending", "K3": "K3 · Win-back", "K4": "K4 · Invite another couple",
}
SOURCES = {
    "search": "Search", "instagram": "Instagram", "reddit": "Reddit", "product_hunt": "Product Hunt",
    "word_of_mouth": "Word of mouth", "referral": "Referral", "bluesky": "Bluesky",
}
CSS = """
<style>
@font-face {{ font-family: 'Pixelify Sans'; src: url(data:font/ttf;base64,{font}) format('truetype');
  font-weight: 400 700; }}
html, body, .stApp, .stApp *:not([data-testid="stIconMaterial"]):not([class*="material-symbols"]) {{
  font-family: {body_font} !important; -webkit-font-smoothing: antialiased; }}
#root .stApp h1, #root .stApp h2, #root .stApp h3, #root .stApp h1 *, #root .stApp h2 *, #root .stApp h3 *,
#root [data-testid="stMetricValue"], #root [data-testid="stMetricValue"] * {{ font-family: 'Pixelify Sans' !important; font-variant-ligatures: none !important; }}
.stApp *, [data-baseweb] {{ border-radius: 0 !important; }}
[data-testid="stSidebar"] {{ border-right: 3px solid {ink}; }}
[data-testid="stHeader"] {{ background: transparent; }}
.stButton button, .stDownloadButton button, .stFormSubmitButton button {{
  border: 3px solid {ink} !important; box-shadow: 4px 4px 0 {ink}; color: {ink}; background: {paper_light}; }}
.stButton button:hover, .stFormSubmitButton button:hover {{ background: {butter}; color: {ink}; }}
.stButton button:active {{ box-shadow: none; transform: translate(4px, 4px); }}
.stButton button[kind="primary"] {{ background: {ink}; color: {paper_light}; }}
.stButton button[kind="primary"]:hover {{ background: {starlight}; color: {paper_light}; }}
button:focus-visible {{ outline: 3px solid {starlight} !important; outline-offset: 2px; }}
[data-testid="stExpander"] details, [data-testid="stMetric"] {{
  border: 3px solid {ink}; background: {paper_light}; box-shadow: 5px 5px 0 {cocoa}; }}
[data-testid="stMetric"] {{ padding: 12px 16px; }}
[data-testid="stMetricValue"] {{ font-size: 1.9rem; }}
.note {{ border-left: 6px solid {butter}; background: {paper_light}; padding: 8px 14px; margin: 4px 0 14px; }}
.stApp code {{ color: {cocoa} !important; background: {paper_light} !important; }}
[data-testid="stAlertContainer"] {{ background: {paper_light} !important; border: 3px solid {ink}; }}
[data-testid="stAlertContainer"] * {{ color: {ink} !important; }}
</style>
"""


@st.cache_resource
def database() -> sqlite3.Connection:
    load_env()
    return connect()


@st.cache_resource
def _css() -> str:
    font = base64.b64encode((ROOT / brand()["font"]).read_bytes()).decode()
    return CSS.format(font=font, body_font=brand()["body_font"], **brand()["palette"])


def setup(title: str) -> sqlite3.Connection:
    st.set_page_config(page_title=f"{title} · Soultied console", layout="wide")
    st.markdown(_css(), unsafe_allow_html=True)
    st.title(title)
    return database()


def note(text: str) -> None:
    """Our own fixed text only. Never pass user content here, because it's rendered as HTML."""
    st.markdown(f'<div class="note">{text}</div>', unsafe_allow_html=True)


def now(conn: sqlite3.Connection) -> datetime:
    return SharedClock(conn).now()


def local(at: datetime, zone: str) -> str:
    return at.astimezone(ZoneInfo(zone)).strftime("%a %d %b, %H:%M")


def clock_bar(conn: sqlite3.Connection) -> None:
    clock = SharedClock(conn)
    zone = settings()["approval"]["timezone"]
    left, right = st.columns([4, 1], vertical_alignment="center")
    if not clock.is_simulated():
        left.markdown(f"**Time (IST):** {local(clock.now(), zone)}")
        return
    state = "paused" if clock.paused() else "running"
    left.markdown(f"**Simulated time (IST):** {local(clock.now(), zone)} · {state} · **all couples are synthetic**")
    if right.button("Resume" if clock.paused() else "Pause", key="clock_toggle", width="stretch"):
        if clock.paused():
            with conn:   # the founder takes over from any automatic pause
                conn.execute("DELETE FROM kv WHERE key = 'auto_paused'")
            clock.resume()
        else:
            clock.pause()
        st.rerun()
