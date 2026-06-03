"""Shared user context bar shown on every page."""

from __future__ import annotations

import streamlit as st


def render_context_strip(formatted: dict) -> None:
    ctx = formatted.get("user_context") or {}
    if not ctx.get("city") and not ctx.get("university"):
        return

    city = ctx.get("city", "—")
    uni = ctx.get("university", "—")
    course = ctx.get("course", "—")
    budget = int(ctx.get("monthly_budget") or 0)
    state = ctx.get("state") or city
    cat = ctx.get("category", "General")

    st.markdown(
        f'<div class="cos-context-strip cos-wrap-text">'
        f'<span class="cos-ai-badge">🧠 Active context</span> '
        f"<b>{uni}</b> · {city}, {state} · {course} · "
        f"₹{budget:,}/mo · {cat}"
        f"</div>",
        unsafe_allow_html=True,
    )
