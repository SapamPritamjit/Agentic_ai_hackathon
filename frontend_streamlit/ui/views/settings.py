"""Settings — system health, connectivity, diagnostics."""

from __future__ import annotations

import os
import sys

import streamlit as st

from services.api_client import CampusOSClient
from ui.primitives import render_section_header


def _check_api(base_url: str) -> dict:
    try:
        return CampusOSClient(base_url).health()
    except Exception as exc:
        return {"status": "offline", "error": str(exc)}


def render_settings_page() -> None:
    render_section_header("Settings", "System health & developer controls", "⚙️")

    base = st.session_state.get("api_url", "local").rstrip("/")
    new_url = st.text_input(
        "Runtime or API URL",
        value=base,
        key="settings_api_url",
        help="Use 'local' on Streamlit Cloud, or paste a hosted FastAPI URL.",
    )
    c1, c2 = st.columns(2)
    with c1:
        if st.button("Save runtime", use_container_width=True):
            st.session_state.api_url = new_url.strip().rstrip("/")
            st.success("Runtime saved")
    with c2:
        if st.button("Run diagnostics", use_container_width=True):
            st.session_state.run_diagnostics = True

    st.markdown("---")
    render_section_header("Connectivity", icon="🔌")
    health = _check_api(st.session_state.api_url)

    if health.get("status") == "offline":
        st.error(f"CampusOS runtime unreachable: {health.get('error', 'unknown')}")
    else:
        st.success(f"CampusOS runtime healthy · v{health.get('version', '?')} · {health.get('runtime', 'api')}")

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("API", health.get("status", "—"))
    m2.metric("LLM (Groq)", "Ready" if health.get("groq_configured") else "Not configured")
    m3.metric("Search (Tavily)", "Ready" if health.get("tavily_configured") else "Optional")
    m4.metric("Model", (health.get("model") or "—")[:20])
    available_models = health.get("available_models") or []
    if available_models:
        st.caption("Available Groq models: " + ", ".join(available_models))

    st.markdown("---")
    render_section_header("AI & memory", icon="🧠")
    c1, c2, c3 = st.columns(3)
    c1.metric("Vector memory", health.get("memory", "—"))
    c2.metric("Agents", len(health.get("agents") or []))
    c3.metric("Calendar events", health.get("calendar_events", 0))

    st.markdown("---")
    render_section_header("Session", icon="👤")
    uid = st.session_state.get("user_id", "student_001")
    st.caption(f"User ID: `{uid}` · Demo mode: **{st.session_state.get('demo_mode')}**")
    prof = st.session_state.store.get_profile(uid) if st.session_state.get("store") else {}
    if prof:
        st.json({k: prof.get(k) for k in ("city", "university", "course", "monthly_budget", "career_goal")})

    st.markdown("---")
    render_section_header("Developer", icon="🛠")
    st.session_state.demo_mode = st.toggle("Demo mode (no LLM calls)", value=st.session_state.demo_mode)
    st.session_state.show_raw = st.toggle("Show developer JSON on Command Center", value=st.session_state.show_raw)

    if st.session_state.get("run_diagnostics"):
        st.session_state.run_diagnostics = False
        with st.expander("Diagnostic output", expanded=True):
            st.write("**Python**", sys.version.split()[0])
            st.write("**CAMPUSOS_API_URL**", os.getenv("CAMPUSOS_API_URL", "(not set)"))
            st.write("**GROQ_API_KEY**", "set" if os.getenv("GROQ_API_KEY") else "missing")
            st.write("**Selected Groq model**", st.session_state.get("groq_model", "auto"))
            try:
                import folium
                st.write("**folium**", folium.__version__)
            except ImportError:
                st.write("**folium** not installed")
            try:
                import chromadb
                st.write("**chromadb**", chromadb.__version__)
            except ImportError:
                st.write("**chromadb** (backend only)")

            store = st.session_state.get("store")
            if store:
                runs = store.get_latest_formatted(uid)
                st.write("**Cached formatted payload**", "yes" if runs else "no")
            st.json(health)

    if st.button("Clear session cache", type="secondary"):
        st.session_state.last_formatted = None
        st.session_state.last_result = None
        st.toast("Session cache cleared")
