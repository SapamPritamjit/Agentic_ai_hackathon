"""Central page router — one navigation system for all CampusOS views."""

from __future__ import annotations

import logging

import streamlit as st

from services.actions import build_action_center
from services.insights import build_insights
from services.safe_ui import render_error_boundary, user_friendly_error
from ui.action_center import render_action_center
from ui.context_strip import render_context_strip
from ui.dashboard import render_command_center, render_dashboard_overview, render_run_console
from ui.insights_panel import render_insights_panel
from ui.views.settings import render_settings_page
from views import (
    render_academic_tab,
    render_career_tab,
    render_finance_tab,
    render_government_tab,
    render_housing_tab,
    render_travel_tab,
)
from views.memory_hub import render_memory_hub

logger = logging.getLogger(__name__)


def _ensure_user_context(formatted: dict) -> dict:
    if formatted.get("user_context"):
        return formatted
    store = st.session_state.get("store")
    uid = st.session_state.get("user_id", "student_001")
    if store:
        prof = store.get_profile(uid)
        if prof:
            return {**formatted, "user_context": prof}
    return formatted


def render_page(page: str, formatted: dict, result: dict | None, uid: str) -> None:
    formatted = _ensure_user_context(formatted)
    render_context_strip(formatted)

    try:
        _render_page_inner(page, formatted, result, uid)
    except Exception as exc:
        logger.exception("Page failed: %s", page)
        user_friendly_error(
            f"The {page} section is temporarily unavailable",
            "Retry, switch tabs, or run Command Center again.",
            exc,
        )
        if st.button("Retry", key=f"retry_page_{page}"):
            st.rerun()


def _render_page_inner(page: str, formatted: dict, result: dict | None, uid: str) -> None:
    if page == "Dashboard":
        render_error_boundary(
            lambda: render_dashboard_overview(formatted, result),
            f"The {page} overview is temporarily unavailable",
            "Try refreshing or switching to Command Center"
        )
    elif page == "Command Center":
        render_error_boundary(
            lambda: render_run_console(),
            "Command console is temporarily unavailable",
            "Try refreshing the page"
        )
        if result and formatted:
            st.markdown("---")
            render_error_boundary(
                lambda: render_command_center(formatted, result),
                "Command center results are temporarily unavailable",
                "Try running the command again"
            )
            if st.session_state.get("show_raw"):
                with st.expander("Developer payload"):
                    st.code(formatted, language="json")
        elif not result:
            st.info("Enter a command and click **Execute CampusOS Agents**.")
    elif page == "Housing":
        render_error_boundary(
            lambda: render_housing_tab(formatted),
            "Housing module is temporarily unavailable",
            "Try refreshing or switching tabs"
        )
    elif page == "Career":
        render_error_boundary(
            lambda: render_career_tab(formatted),
            "Career module is temporarily unavailable",
            "Try refreshing or switching tabs"
        )
    elif page == "Academic":
        render_error_boundary(
            lambda: render_academic_tab(formatted),
            "Academic module is temporarily unavailable",
            "Try refreshing or switching tabs"
        )
    elif page == "Finance":
        render_error_boundary(
            lambda: render_finance_tab(formatted),
            "Finance module is temporarily unavailable",
            "Try refreshing or switching tabs"
        )
    elif page == "Government":
        render_error_boundary(
            lambda: render_government_tab(formatted),
            "Government module is temporarily unavailable",
            "Try refreshing or switching tabs"
        )
    elif page == "Travel":
        render_error_boundary(
            lambda: render_travel_tab(formatted),
            "Travel module is temporarily unavailable",
            "Try refreshing or switching tabs"
        )
    elif page == "Memory Hub":
        render_error_boundary(
            lambda: render_memory_hub(st.session_state.store, uid),
            "Memory hub is temporarily unavailable",
            "Try refreshing or switching tabs"
        )
    elif page == "AI Insights":
        render_error_boundary(
            lambda: render_insights_panel(build_insights(formatted, result)),
            "AI insights are temporarily unavailable",
            "Try refreshing or running a new command"
        )
    elif page == "Actions":
        render_error_boundary(
            lambda: _render_actions_page(formatted, result, uid),
            "Action center is temporarily unavailable",
            "Try refreshing or switching tabs"
        )
    elif page == "Settings":
        render_error_boundary(
            lambda: render_settings_page(),
            "Settings page is temporarily unavailable",
            "Try refreshing the page"
        )
    else:
        st.session_state.nav_page = "Command Center"
        st.rerun()


def _render_actions_page(formatted: dict, result: dict | None, uid: str) -> None:
    """Helper to render actions page with error handling."""
    actions = build_action_center(formatted, result)
    st.session_state.store.sync_actions(uid, actions)
    render_action_center(actions, uid, st.session_state.store, compact=False)
