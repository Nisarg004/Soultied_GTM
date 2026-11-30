from __future__ import annotations

from collections import defaultdict
from pathlib import Path

import streamlit as st

from console.ui import LABELS, clock_bar, local, note, now, setup
from gtm.clock import SharedClock
from gtm.config import settings
from gtm.pipeline import demo_places
from gtm.review import QueuedGroup, QueuedMessage, approve, queue, reject
from gtm.state import load_state

conn = setup("Queue")
REASONS = {r: r.replace("_", " ").capitalize() for r in settings()["approval"]["reject_reasons"]}


def flash(text: str, ok: bool = True) -> None:
    st.session_state["flash"] = (text, ok)


# Callbacks get the IDs that were on screen, so a click can't approve a draft the founder hasn't seen.
def do_approve(group_ids: list[str]) -> None:
    approve(conn, group_ids, now(conn), clock=SharedClock(conn))
    flash(f"Approved {len(group_ids)}. Each one sends in its window, after a last check of the rules.")


def do_reject(group_id: str) -> None:
    reason = st.session_state[f"reason_{group_id}"]
    reject(conn, group_id, reason, now(conn), clock=SharedClock(conn))
    flash(f"Rejected: {REASONS[reason].lower()}.")


def do_edit(group: QueuedGroup) -> None:
    edits = {}
    for m in group.messages:
        fields = {f: st.session_state.get(f"{f}_{m.id}", getattr(m.content, f))
                  for f in ("subject", "text", "share_text", "card")}
        if any(value != getattr(m.content, f) for f, value in fields.items()):
            edits[m.id] = fields
    problems = approve(conn, [group.group_id], now(conn), edits=edits, clock=SharedClock(conn))
    if problems:
        flash("Not approved. Please fix: " + ", ".join(problems), ok=False)
    else:
        flash("Approved with your edits." if edits else "Approved. You hadn't changed anything.")


def guard_line(m: QueuedMessage) -> str:
    p = m.provenance
    if p["fallback"]:
        return f"Hand-written template (reason: {p['fallback_reason']})"
    scores = " · ".join(f"{k} {v}/5" for k, v in p["attempts"][-1]["scores"].items())
    redo = f" · rewritten {p['regenerations']}x" if p["regenerations"] else ""
    return f"Passed the guard · {scores}{redo} · written by {p['model']}"


def show_message(m: QueuedMessage) -> None:
    state = load_state(conn, m.place_id)
    zone, guessed = state.zone_of(m.user_id) if state else ("UTC", True)
    when = local(m.send_at, zone) + (" (time zone guessed from country)" if guessed else "")
    held = " · **held for quiet hours or the daily limit**" if m.deferred else ""
    st.markdown(f"**To the {m.role}** · {m.channel.replace('_', '-')} · {when} their time ({zone}){held}")
    text, art = st.columns([3, 2]) if m.card_path else (st.container(), None)
    with text:
        if m.channel == "in_app":
            st.caption("They haven't agreed to this kind of message, so it's a card on their next visit")
            st.text(m.content.card)
            if m.content.share_text:
                st.caption("Message they can copy")
                st.text(m.content.share_text)
        else:
            st.markdown("**Subject**")
            st.text(m.content.subject)
            st.text(m.content.body)
        st.caption(guard_line(m))
        failed = [a for a in m.provenance["attempts"] if a["lint"]]
        if failed:
            st.warning("The guard rejected an earlier draft: " + ", ".join(failed[0]["lint"]))
            st.text(str(failed[0]["draft"].get("body", "")))
    if art is not None and m.card_path and Path(m.card_path).exists():
        art.image(m.card_path, caption="Room card, for the inviter to share", width="stretch")


def show_group(group: QueuedGroup, first: bool) -> None:
    gid = group.group_id
    st.markdown(f"#### {LABELS[group.trigger]}")
    st.markdown(f"`{group.place_id}` · **Why now:** {group.why}")
    for m in group.messages:
        show_message(m)
    yes, why, no = st.columns([2, 2, 1], vertical_alignment="bottom")
    yes.button("Approve", key=f"yes_{gid}", type="primary", width="stretch",
               shortcut="a" if first else None, on_click=do_approve, args=([gid],))
    why.selectbox("Reason to reject", list(REASONS), format_func=REASONS.__getitem__, key=f"reason_{gid}")
    no.button("Reject", key=f"no_{gid}", width="stretch",
              shortcut="x" if first else None, on_click=do_reject, args=(gid,))
    if st.toggle("Edit first", key=f"edit_{gid}"):
        for m in group.messages:
            st.caption(f"For the {m.role}")
            st.text_input("Subject", m.content.subject, key=f"subject_{m.id}")
            st.text_area("Email text", m.content.text, key=f"text_{m.id}", height=200)
            if m.content.share_text:
                st.text_area("Message to share", m.content.share_text, key=f"share_text_{m.id}")
            st.text_area("In-app card", m.content.card, key=f"card_{m.id}")
        st.button("Save edits and approve", key=f"save_{gid}", on_click=do_edit, args=(group,))
    st.divider()


def show_batch(trigger: str, groups: list[QueuedGroup]) -> None:
    """Show every different text once, so the founder has read all the copy before approving the batch."""
    by_text: dict[tuple[int | None, str], list[QueuedGroup]] = defaultdict(list)
    for g in groups:
        for m in g.messages:
            by_text[(m.variant_id, m.channel)].append(g)
    with st.expander(f"{LABELS[trigger]} · {len(groups)} waiting · {len(by_text)} different texts"):
        ids = [g.group_id for g in groups]
        st.button(f"Approve all {len(ids)}", key=f"all_{trigger}", type="primary",
                  help="Read each text below first. Names and dates vary, but the wording doesn't.",
                  on_click=do_approve, args=(ids,))
        for (variant, channel), users in by_text.items():
            sample = next(m for m in users[0].messages if (m.variant_id, m.channel) == (variant, channel))
            st.caption(f"Used in {len(users)} messages · {channel.replace('_', '-')} · {guard_line(sample)}")
            if channel == "in_app":
                st.text("\n\n".join(t for t in (sample.content.card, sample.content.share_text) if t))
            else:
                st.text(f"{sample.content.subject}\n\n{sample.content.body}")
            st.divider()
        if st.toggle("Review one at a time", key=f"single_{trigger}"):
            for g in groups[:5]:
                show_group(g, first=False)
            if len(groups) > 5:
                st.caption(f"Showing 5 of {len(groups)}. More appear as you go.")


@st.fragment(run_every=settings()["dashboard"]["refresh_seconds"])
def live_queue() -> None:
    clock_bar(conn)
    if "flash" in st.session_state:
        text, ok = st.session_state["flash"]
        (st.success if ok else st.error)(text)
    groups = queue(conn)
    if not groups:
        st.info("Nothing is waiting for you.")
        return
    demo = [g for g in groups if g.place_id in demo_places()]
    if demo:
        st.subheader("Demo couples (fictional)")
        for i, g in enumerate(demo):
            show_group(g, first=i == 0)
    rest: dict[str, list[QueuedGroup]] = defaultdict(list)
    for g in groups:
        if g.place_id not in demo_places():
            rest[g.trigger].append(g)
    if rest:
        st.subheader("Everyone else, grouped by moment")
        for trigger, items in rest.items():
            show_batch(trigger, items)


note("Press <b>A</b> to approve or <b>X</b> to reject the first demo couple. Target: 10 minutes a day or less.")
live_queue()
