"""Live agent pipeline visualization."""

import streamlit as st

from agents.registry import AGENTS


def render_agent_pipeline(agent_status: dict, activated: list[str] | None = None) -> None:
    activated = activated or []
    with st.container():
        st.markdown('<div class="glass" style="padding:1rem;margin-bottom:1rem;">', unsafe_allow_html=True)
        st.caption("🧠 Live agent pipeline · finance → housing → career collaboration")
        cols = st.columns(len(AGENTS))
        state_icons = {"pending": "⏳", "running": "🔄", "success": "✅", "error": "❌"}

        for col, meta in zip(cols, AGENTS):
            info = agent_status.get(meta.key, {}) if agent_status else {}
            state = info.get("state", "pending") if isinstance(info, dict) else "pending"
            if meta.key in activated and state == "pending":
                state = "success"
            with col:
                st.markdown(
                    f"""
<div style="text-align:center;padding:0.65rem;border-radius:12px;
border:1px solid {meta.color}55;background:rgba(15,23,42,0.75);
box-shadow:0 0 18px {meta.color}22;">
<div style="font-size:1.35rem">{meta.icon}</div>
<div style="font-size:0.78rem;font-weight:600;color:#e2e8f0">{meta.name}</div>
<div style="font-size:0.68rem;color:#94a3b8">{state_icons.get(state, "•")} {state}</div>
</div>""",
                    unsafe_allow_html=True,
                )
        st.markdown("</div>", unsafe_allow_html=True)
