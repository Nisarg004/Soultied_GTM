from __future__ import annotations

import streamlit as st
import streamlit.components.v1 as components

from console.ui import clock_bar, note, now, setup
from gtm.brief import build, render_html, render_markdown

conn = setup("Brief")
clock_bar(conn)
note("Your Monday brief: what to decide this week, in plain words. It reads the same numbers as the dashboard "
     "and holds no names, emails or user IDs.")

brief = build(conn, now(conn))
page = render_html(brief)
components.html(page, height=1500, scrolling=True)
left, right = st.columns(2)
left.download_button("Download as a web page", page, file_name="monday_brief.html", mime="text/html")
right.download_button("Download as text", render_markdown(brief), file_name="monday_brief.md", mime="text/markdown")
