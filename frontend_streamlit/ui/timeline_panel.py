"""Global Next 7 Days AI timeline."""

from __future__ import annotations

import streamlit as st

from services.timeline_aggregator import build_seven_day_timeline
from ui.primitives import render_section_header


def render_global_timeline(formatted: dict, actions: list[dict] | None = None) -> None:
    events = build_seven_day_timeline(formatted, actions)
    if not events:
        return

    render_section_header("Next 7 Days", "Unified AI timeline across all agents", "📅")
    urgent = [e for e in events if e.get("priority") == "high"]
    rest = [e for e in events if e.get("priority") != "high"]

    for ev in urgent[:3]:
        _render_event(ev, expanded=True)
    if rest:
        with st.expander(f"Upcoming ({len(rest)} more)", expanded=False):
            for ev in rest:
                _render_event(ev, expanded=False)


def _render_event(ev: dict, expanded: bool = False) -> None:
    p = ev.get("priority", "medium")
    pclass = {
        "high": "cos-priority-urgent",
        "medium": "cos-priority-medium",
        "low": "cos-priority-info",
    }.get(p, "cos-priority-info")
    with st.container(border=True):
        st.markdown(f'<div class="cos-glass-card {pclass}">', unsafe_allow_html=True)
        st.markdown(
            f"**{ev.get('icon', '•')} {ev.get('day_label', '')}** — {ev.get('title', '')}  \n"
            f"<span style='color:#94a3b8'>{ev.get('body', '')}</span>",
            unsafe_allow_html=True,
        )
        st.caption(f"Agent: {ev.get('agent', 'system').title()} · Priority: {p.upper()}")
        st.markdown("</div>", unsafe_allow_html=True)
