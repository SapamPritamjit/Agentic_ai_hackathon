"""Career tab — safe apply actions."""

import streamlit as st

from services.narrative import career_intro
from services.safe_ui import safe_link_button
from ui.context_banner import render_ai_banner
from ui.primitives import render_chips, render_empty_state, render_section_header, render_timeline


def render_internship_card(job: dict, idx: int = 0) -> None:
    with st.container(border=True):
        c1, c2 = st.columns([3, 1])
        with c1:
            st.subheader(job.get("title", "Internship"))
            st.markdown(f"**{job.get('company', 'Company')}** · 📍 {job.get('location', '—')}")
            m1, m2, m3 = st.columns(3)
            m1.metric("Stipend", job.get("stipend", "—"))
            m2.metric("Duration", job.get("duration", "—"))
            m3.metric("Deadline", job.get("deadline", "Rolling"))
            skills = job.get("skills") or []
            if skills:
                render_chips(skills[:8], "info")
        with c2:
            url = job.get("apply_link")
            if not safe_link_button("Apply now", url, key=f"apply_job_{idx}", use_container_width=True):
                st.caption("Apply link unavailable")
                if st.button("Search manually", key=f"search_job_{idx}", use_container_width=True):
                    q = job.get("title", "intern").replace(" ", "+")
                    st.markdown(
                        f'[Open job search ↗](https://www.linkedin.com/jobs/search/?keywords={q})',
                        unsafe_allow_html=True,
                    )
            try:
                if st.button("Save", key=f"save_job_{idx}", use_container_width=True):
                    store = st.session_state.get("store")
                    if store:
                        store.save_item(
                            st.session_state.user_id,
                            "internship",
                            job.get("title", "Internship"),
                            job,
                        )
                        st.toast("Saved to Memory Hub")
            except Exception:
                pass


def render_career_tab(formatted: dict) -> None:
    career = formatted.get("career") or {}
    jobs = formatted.get("internships") or career.get("internships") or []

    render_section_header("Career", "Internships & skill roadmap", "💼")
    render_ai_banner(career_intro(formatted), "medium" if jobs else "info")

    if not jobs:
        render_empty_state("No internships found.", "Try: Find Python internships in Hyderabad.")
        return

    for i, job in enumerate(jobs[:3]):
        render_internship_card(job, i)
    if len(jobs) > 3:
        with st.expander(f"More opportunities ({len(jobs) - 3})", expanded=False):
            for i, job in enumerate(jobs[3:]):
                render_internship_card(job, i + 10)

    roadmap = career.get("skill_roadmap_weeks") or []
    if roadmap:
        with st.expander("Skill roadmap", expanded=False):
            timeline = [
                {
                    "title": f"Week {w.get('week', i+1)}: {w.get('focus', '')}",
                    "body": "\n".join(f"• {t}" for t in (w.get("tasks") or [])),
                    "badge": f"W{w.get('week', i+1)}",
                }
                for i, w in enumerate(roadmap)
            ]
            render_timeline(timeline)

    tips = career.get("application_tips") or []
    if tips:
        with st.expander("Application strategy", expanded=False):
            for t in tips:
                st.markdown(f"- {t}")
