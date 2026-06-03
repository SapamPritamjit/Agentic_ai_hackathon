"""Memory Hub — saved items, runs, profile."""

import streamlit as st

from ui.primitives import render_section_header


def render_memory_hub(store, user_id: str) -> None:
    render_section_header("Memory Hub", "Personalization & saved intelligence", "🧠")

    profile = store.get_profile(user_id)
    if profile:
        with st.container(border=True):
            c1, c2, c3 = st.columns(3)
            c1.metric("University", profile.get("university", "—"))
            c2.metric("City", profile.get("city", "—"))
            c3.metric("Budget", f"₹{int(profile.get('monthly_budget') or 0):,}")

    saved_intern = store.list_saved(user_id, "internship")
    saved_housing = store.list_saved(user_id, "housing")
    saved_scholar = store.list_saved(user_id, "scholarship")

    t1, t2, t3 = st.tabs(["Saved internships", "Saved housing", "Scholarships"])
    with t1:
        if not saved_intern:
            st.caption("Save internships from the Career tab.")
        for s in saved_intern:
            st.markdown(f"**{s.get('title', 'Item')}** — {s.get('payload', {})}")
    with t2:
        for s in saved_housing:
            st.markdown(f"**{s.get('title')}**")
    with t3:
        for s in saved_scholar:
            st.markdown(f"**{s.get('title')}**")

    progress = store.get_study_progress(user_id)
    if progress:
        render_section_header("Study progress", icon="📈")
        for week, data in progress.items():
            st.checkbox(week, value=data.get("completed"), disabled=True)
