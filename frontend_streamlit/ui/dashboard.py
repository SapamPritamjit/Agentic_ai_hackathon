"""Command Center — main OS dashboard."""

from __future__ import annotations

import streamlit as st

from services.actions import build_action_center
from services.api_client import CampusOSClient
from services.insights import build_insights
from services.narrative import finance_intro
from ui.action_center import render_action_center
from ui.context_banner import render_ai_banner
from ui.insights_panel import render_insights_panel
from services.insights import _fp as insights_fingerprint
from ui.orchestration_panel import render_orchestration_live
from services.safe_ui import user_friendly_error
from ui.primitives import render_metric_row, render_section_header
from ui.timeline_panel import render_global_timeline


def render_run_console() -> None:
    with st.form("campusos_run", border=True):
        render_section_header("AI Command", "Describe what CampusOS should handle", "⌘")
        c1, c2 = st.columns(2)
        with c1:
            st.session_state.profile_university = st.text_input(
                "University",
                value=st.session_state.get("profile_university", ""),
                placeholder="e.g. MTU",
            )
            st.session_state.profile_city = st.text_input(
                "City",
                value=st.session_state.get("profile_city", ""),
                placeholder="e.g. Imphal",
            )
        with c2:
            st.session_state.profile_course = st.text_input(
                "Course",
                value=st.session_state.get("profile_course", ""),
                placeholder="e.g. BTech CSE",
            )
            st.session_state.profile_budget = st.number_input(
                "Monthly budget (₹)",
                min_value=0,
                value=int(st.session_state.get("profile_budget") or 0),
                step=1000,
            )
        task = st.text_area(
            "Command",
            height=100,
            placeholder="e.g. PG near campus, internships, scholarships, 30-day ML plan",
            value=st.session_state.get("last_task", ""),
        )
        run = st.form_submit_button("⚡ Execute CampusOS Agents", use_container_width=True)

    if run and task.strip():
        from state.session import sync_profile_fingerprint

        st.session_state.last_task = task
        client = CampusOSClient(st.session_state.api_url)
        uid = st.session_state.user_id
        profile = {
            "user_id": uid,
            "university": (st.session_state.profile_university or "").strip(),
            "city": (st.session_state.profile_city or "").strip(),
            "course": (st.session_state.profile_course or "").strip(),
            "monthly_budget": st.session_state.profile_budget,
        }
        if not profile["city"]:
            st.error("Set your city before running agents.")
            st.stop()
        sync_profile_fingerprint()
        client.update_profile(profile)
        st.session_state.store.upsert_profile(uid, profile)
        st.session_state.last_formatted = None
        st.session_state.last_result = None
        try:
            from ui.execution_flow import run_with_live_flow
            result, formatted = run_with_live_flow(
                client, uid, task, demo=st.session_state.demo_mode
            )
            st.session_state.last_result = result
            formatted["_insights_fp"] = insights_fingerprint(formatted)
            if not formatted.get("user_context"):
                formatted["user_context"] = profile
            st.session_state.last_formatted = formatted
            st.session_state.store.save_run(uid, task, result, formatted)
            actions = build_action_center(formatted, result)
            st.session_state.store.sync_actions(uid, actions)
            st.success("CampusOS execution complete")
            st.rerun()
        except Exception as exc:
            user_friendly_error(
                "Execution failed",
                "Verify backend is online, city is filled, and retry. Use Demo mode to test UI without API keys.",
                exc,
            )


def _ensure_context(formatted: dict) -> dict:
    if formatted.get("user_context"):
        return formatted
    uid = st.session_state.user_id
    prof = st.session_state.store.get_profile(uid)
    if prof:
        formatted = {**formatted, "user_context": prof}
    return formatted


def render_command_center(formatted: dict, result: dict, *, show_timeline: bool = True, compact_actions: bool = False) -> None:
    formatted = _ensure_context(formatted)
    render_ai_banner(
        result.get("summary") or finance_intro(formatted),
        "high" if (formatted.get("finance") or {}).get("verdict") == "critical" else "info",
    )

    render_metric_row([
        {"label": "Agents", "value": len(result.get("agents_activated", []))},
        {"label": "Actions", "value": len(build_action_center(formatted, result))},
        {"label": "Runtime", "value": f"{result.get('elapsed_seconds', 0)}s"},
        {"label": "Mode", "value": "Demo" if result.get("demo_mode") else "Live AI"},
    ])

    render_orchestration_live(result.get("agent_status", {}), result.get("agents_activated", []))

    insights = build_insights(formatted, result)
    with st.expander("✨ AI Insights", expanded=not compact_actions):
        render_insights_panel(insights)

    uid = st.session_state.user_id
    stored = st.session_state.store.list_actions(uid)
    if not stored:
        stored = build_action_center(formatted, result)
        st.session_state.store.sync_actions(uid, stored)
    else:
        stored = build_action_center(formatted, result)

    if show_timeline:
        render_global_timeline(formatted, stored)

    render_action_center(stored, uid, st.session_state.store, compact=compact_actions)

    if not compact_actions:
        _render_progress_summary(formatted, uid)


def render_dashboard_overview(formatted: dict, result: dict | None) -> None:
    """Dashboard — at-a-glance OS without full command form."""
    render_section_header("Dashboard", "Your student OS snapshot", "📊")
    if not result or not formatted.get("agents"):
        st.info("Open **Command Center** to run CampusOS agents, or enable Demo mode.")
        render_run_console()
        return
    render_command_center(formatted, result, show_timeline=True, compact_actions=True)


def _render_progress_summary(formatted: dict, user_id: str) -> None:
    with st.expander("Progress metrics", expanded=False):
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Internships", len(formatted.get("internships") or []))
        c2.metric("Housing", len((formatted.get("housing") or {}).get("listings") or []))
        c3.metric("Scholarships", len(formatted.get("scholarships") or []))
        c4.metric("Done", sum(1 for a in st.session_state.store.list_actions(user_id) if a.get("completed")))
