"""Academic tab view."""

import streamlit as st

from services.narrative import academic_intro
from ui.context_banner import render_ai_banner
from ui.primitives import (
    render_chips,
    render_empty_state,
    render_metric_row,
    render_section_header,
    render_wrapped_block,
)


def render_academic_tab(formatted: dict) -> None:
    ac = formatted.get("academic") or {}
    render_section_header("Academic", "Study plan & schedule", "📚")

    if not ac or not (ac.get("weeks") or ac.get("title")):
        render_empty_state(
            "No study plan generated.",
            "Ask for a 30-day ML exam plan or semester schedule.",
            icon="📚",
        )
        return

    title = ac.get("title", "Study plan")
    st.markdown(f'<h3 class="cos-wrap-text">{title}</h3>', unsafe_allow_html=True)

    render_metric_row(
        [
            {"label": "Duration", "value": f"{ac.get('total_days', '—')} days"},
            {"label": "Daily hours", "value": f"{ac.get('daily_hours', '—')} h"},
            {"label": "Weeks", "value": len(ac.get("weeks") or [])},
        ],
        wrap=True,
    )

    routine = ac.get("daily_routine") or {}
    if routine:
        render_section_header("Daily routine", icon="⏰")
        c1, c2, c3 = st.columns(3)
        with c1:
            render_wrapped_block("Morning", routine.get("morning", "—"))
        with c2:
            render_wrapped_block("Afternoon", routine.get("afternoon", "—"))
        with c3:
            render_wrapped_block("Evening", routine.get("evening", "—"))

    weeks = ac.get("weeks") or []
    render_section_header("Weekly timeline", icon="🗓")
    store = st.session_state.get("store")
    uid = st.session_state.get("user_id", "student_001")
    progress = store.get_study_progress(uid) if store else {}

    for i, week in enumerate(weeks):
        wnum = week.get("week", i + 1)
        week_key = f"week_{wnum}"
        topics = week.get("topics") or []
        goals = week.get("goals") or []
        with st.expander(f"Week {wnum}", expanded=(i == 0 and wnum <= 1)):
            if store:
                done = st.checkbox(
                    "Mark week complete",
                    value=progress.get(week_key, {}).get("completed", False),
                    key=f"study_{week_key}",
                )
                if done != progress.get(week_key, {}).get("completed", False):
                    store.set_study_week(uid, week_key, done)
            if topics:
                st.markdown("**Topics**")
                render_chips(topics, "info")
            if goals:
                st.markdown("**Goals**")
                for g in goals:
                    st.markdown(f'<p class="cos-wrap-text">- {g}</p>', unsafe_allow_html=True)

    priorities = ac.get("priority_topics") or []
    if priorities:
        render_section_header("Priority topics", icon="⭐")
        for p in priorities:
            imp = p.get("importance", "medium")
            variant = "danger" if imp == "high" else ("warn" if imp == "medium" else "default")
            with st.container(border=True):
                c1, c2 = st.columns([3, 1])
                with c1:
                    st.markdown(
                        f'<p class="cos-academic-topic cos-wrap-text"><b>{p.get("name", "Topic")}</b></p>',
                        unsafe_allow_html=True,
                    )
                with c2:
                    st.caption(f"{p.get('hours', '—')} hours")
                render_chips([imp], variant)

    tips = ac.get("tips") or []
    if tips:
        with st.expander("Study tips"):
            for t in tips:
                st.markdown(f'<p class="cos-wrap-text">- {t}</p>', unsafe_allow_html=True)
