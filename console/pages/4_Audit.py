from __future__ import annotations

import csv
import io

import streamlit as st

from console.ui import clock_bar, note, setup
from gtm.pipeline import demo_places

conn = setup("Audit")
clock_bar(conn)
note("Every step: draft, approval, cancellation and send. Each one has a reason code and no user IDs.")

MAX_ROWS = 2000
left, right = st.columns(2)
preset = left.selectbox("Demo couple", ["Any", *demo_places()])
typed = right.text_input("Or any place ID")
place = typed.strip() or (preset if preset != "Any" else "")

where, args = ("WHERE d.place_id = ?", [place]) if place else ("", [])
rows = [dict(r) for r in conn.execute(
    "SELECT substr(d.at, 1, 16) AS at_utc, d.place_id, d.trigger, d.role, d.phase, d.action, d.reason_code, d.channel, substr(d.send_at, 1, 16) AS send_at_utc, d.detail "
    f"FROM decisions d {where} ORDER BY d.id DESC LIMIT ?", [*args, MAX_ROWS])]
st.dataframe(rows, hide_index=True)
if len(rows) == MAX_ROWS:
    st.caption(f"Showing the newest {MAX_ROWS:,}. Choose a place to see its full history.")

if rows:
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=list(rows[0]))
    writer.writeheader()
    writer.writerows(rows)
    st.download_button("Download as CSV", buffer.getvalue(), file_name="audit.csv", mime="text/csv")

if place:
    st.subheader("Messages")
    for m in conn.execute("SELECT * FROM messages WHERE place_id = ? ORDER BY id DESC", (place,)):
        reason = f" ({m['status_reason']})" if m["status_reason"] else ""
        with st.expander(f"{m['trigger']} to the {m['role']} · {m['status']}{reason}"):
            st.caption("Message")
            st.json(m["content"], expanded=True)
            st.caption("How it was made")
            st.json(m["provenance"], expanded=False)
