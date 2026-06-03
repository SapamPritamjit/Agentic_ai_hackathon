"""Contextual AI narrative banner for module pages."""

from __future__ import annotations

import streamlit as st


def render_ai_banner(text: str, priority: str = "info") -> None:
    if not text:
        return
    pclass = {
        "high": "cos-priority-urgent",
        "medium": "cos-priority-medium",
        "low": "cos-priority-info",
        "info": "cos-priority-info",
    }.get(priority, "cos-priority-info")
    st.markdown(
        f'<div class="cos-ai-banner {pclass} cos-wrap-text"><span class="cos-ai-badge">✨ CampusOS</span> {text}</div>',
        unsafe_allow_html=True,
    )
