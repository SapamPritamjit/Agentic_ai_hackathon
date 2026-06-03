"""Government — resilient scholarship CTAs."""

from __future__ import annotations

import streamlit as st

from services.narrative import government_intro
from services.safe_ui import safe_action_row, safe_link_button, valid_url
from services.scholarship_portal import get_portal_bundle
from ui.context_banner import render_ai_banner
from ui.primitives import render_application_flow, render_chips, render_empty_state, render_section_header


def _render_portal_fallback(bundle: dict, key_prefix: str) -> None:
    with st.expander("⚠ Portal temporarily unavailable? Alternatives", expanded=False):
        st.caption(bundle.get("maintenance_hint", ""))
        mirrors = [(m["label"], m["url"]) for m in bundle.get("mirrors", []) if valid_url(m.get("url"))]
        safe_action_row(mirrors, f"{key_prefix}_mirror")
        helpline = bundle.get("helpline", {})
        st.markdown(
            f"**{helpline.get('title', 'Helpline')}** · 📞 {helpline.get('phone', '—')} · "
            f"✉️ {helpline.get('email', '—')}"
        )


def _render_scholarship_ctas(s: dict, idx: int) -> None:
    bundle = get_portal_bundle(s)
    primary = {**bundle["primary"], **{k: s.get(k) or v for k, v in bundle["primary"].items()}}

    st.markdown("**Actions**")
    apply_url = primary.get("apply_url")
    c1, c2 = st.columns(2)
    with c1:
        if not safe_link_button("Apply Now", apply_url, key=f"apply_{idx}", fallback_label="Apply Now (new tab)"):
            st.caption("Action temporarily unavailable")
    with c2:
        if st.button("Portal down?", key=f"portal_chk_{idx}", use_container_width=True):
            st.session_state[f"portal_down_{idx}"] = not st.session_state.get(f"portal_down_{idx}", False)
    if st.session_state.get(f"portal_down_{idx}"):
        st.warning("If NSP shows maintenance, use alternatives below — do not stay on a blank page.")
        _render_portal_fallback(bundle, f"fb_{idx}")

    others = [
        ("Official Website", primary.get("official_url")),
        ("Download Guidelines PDF", primary.get("pdf_url")),
        ("Track Application", primary.get("track_url")),
    ]
    safe_action_row(others, f"gov_{idx}")


def render_scholarship_card(s: dict, idx: int = 0, compact: bool = False) -> None:
    urgency = s.get("deadline_urgency", "medium")
    pclass = {"high": "cos-priority-urgent", "medium": "cos-priority-medium", "low": "cos-priority-info"}.get(
        urgency, "cos-priority-info"
    )

    with st.container(border=True):
        st.markdown(f'<div class="cos-glass-card {pclass} cos-wrap-text">', unsafe_allow_html=True)
        st.subheader(s.get("name", "Scholarship"))
        c1, c2, c3 = st.columns(3)
        c1.metric("Provider", s.get("provider") or "—")
        c2.metric("Amount", s.get("amount", "—"))
        c3.metric("Deadline", s.get("deadline", "—"))

        if s.get("scheme_type"):
            u_variant = "danger" if urgency == "high" else ("warn" if urgency == "medium" else "info")
            render_chips([s.get("scheme_type", "").title(), f"Urgency: {urgency}"], u_variant)

        if s.get("why_match") or s.get("eligibility_reason"):
            st.markdown("**✓ Why this matches you**")
            st.markdown(s.get("why_match") or s.get("eligibility_reason"))

        if not compact:
            progress = int(s.get("application_progress") or 0)
            st.progress(min(progress / 100.0, 1.0), text=f"{progress}% complete")
            if s.get("next_action"):
                st.info(f"**Next:** {s['next_action']}")

        _render_scholarship_ctas(s, idx)
        st.markdown("</div>", unsafe_allow_html=True)


def render_government_tab(formatted: dict) -> None:
    gov = formatted.get("government") or {}
    scholarships = formatted.get("scholarships") or gov.get("scholarships") or []
    ctx = formatted.get("user_context") or {}

    render_section_header("Government", "Scholarships & schemes", "🏛")
    render_ai_banner(
        government_intro(formatted),
        "high" if any(s.get("deadline_urgency") == "high" for s in scholarships) else "info",
    )

    if ctx.get("city"):
        st.caption(
            f"**{ctx.get('university', '')}** · {ctx.get('city', '')} · "
            f"{ctx.get('state', '')} · {ctx.get('category', 'General')}"
        )

    if not scholarships:
        render_empty_state("No scholarships found.", "Mention category/income in your command.")
        return

    urgent = [s for s in scholarships if s.get("deadline_urgency") == "high"]
    other = [s for s in scholarships if s not in urgent]
    for i, s in enumerate(urgent[:3]):
        render_scholarship_card(s, i)
    if other:
        with st.expander(f"More schemes ({len(other)})", expanded=False):
            for i, s in enumerate(other):
                render_scholarship_card(s, i + 10, compact=True)

    steps = gov.get("application_steps") or []
    if steps:
        with st.expander("Application flow", expanded=False):
            from app.services.scholarship_links import NSP
            render_application_flow(steps, portal_urls=NSP)
