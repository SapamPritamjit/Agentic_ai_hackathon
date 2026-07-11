"""Live orchestration visibility during agent execution."""

from __future__ import annotations

import streamlit as st

from services.safe_ui import user_friendly_error

AGENT_STEPS = [
    ("finance", "💰", "Finance agent analyzing budget"),
    ("housing", "🏠", "Housing agent scanning PG/hostel listings"),
    ("career", "💼", "Career agent matching internships"),
    ("academic", "📚", "Academic agent building study roadmap"),
    ("government", "🏛", "Government agent checking scholarships"),
    ("travel", "✈️", "Travel agent building itineraries & routes"),
]


def run_with_live_flow(client, uid: str, task: str, demo: bool) -> tuple[dict, dict]:
    mode = "Demo (simulated contextual data)" if demo else "Live AI (Groq + tools)"
    with st.status(f"CampusOS orchestration · {mode}", expanded=True) as status:
        st.write("🔀 Orchestrator routing intent & agent dependencies")
        for key, icon, label in AGENT_STEPS:
            st.write(f"⏳ {icon} {label}")

        status.update(label="Executing multi-agent pipeline…", state="running")

        try:
            result = client.run_task(
                uid,
                task,
                demo=demo,
                groq_model=st.session_state.get("groq_model", "auto"),
            )
            formatted = client.get_formatted(uid)
        except Exception as exc:
            status.update(label="Execution failed", state="error")
            user_friendly_error(
                "CampusOS could not complete your request",
                "Check API is running, city is set, and retry. Toggle Demo mode to test without LLM.",
                exc,
            )
            raise

        activated = set(result.get("agents_activated") or [])
        agent_status = result.get("agent_status") or {}

        for key, icon, label in AGENT_STEPS:
            if key in activated or key in agent_status:
                state = (agent_status.get(key) or {}).get("state", "success")
                mark = "✅" if state == "success" else ("🔄" if state == "running" else "⚠️")
                st.write(f"{mark} {icon} {label}")

        st.write("📅 Building unified 7-day timeline")
        st.write("⚡ Deduplicating Action Center tasks")
        status.update(label="Orchestration complete", state="complete")

    return result, formatted
