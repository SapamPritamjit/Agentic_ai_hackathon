"""Enhanced multi-agent orchestration visualization with live indicators."""

from __future__ import annotations

import time
from typing import Any

import streamlit as st

from agents.registry import AGENTS

_AGENT_LABELS = {
    "finance": "Analyzing budget allocation & rent ratio",
    "housing": "Scanning PG/hostel listings near campus",
    "career": "Matching internships to your skills & city",
    "academic": "Building personalized study roadmap",
    "government": "Searching scholarships & NSP schemes",
    "travel": "Planning routes, stays & transport hubs",
}

_STATE_STYLES = {
    "pending": {"icon": "⏳", "color": "#64748b", "glow": "rgba(100,116,139,0.2)"},
    "running": {"icon": "🔄", "color": "#a78bfa", "glow": "rgba(167,139,250,0.4)"},
    "success": {"icon": "✅", "color": "#34d399", "glow": "rgba(52,211,153,0.3)"},
    "error": {"icon": "⚠️", "color": "#f87171", "glow": "rgba(248,113,113,0.3)"},
}


def render_orchestration_live(agent_status: dict, activated: list[str] | None = None) -> None:
    """Render live orchestration panel with animated agent states."""
    activated = activated or []
    st.markdown('<div class="glass cos-orchestration-panel">', unsafe_allow_html=True)
    
    # Header with live indicator
    col1, col2 = st.columns([3, 1])
    with col1:
        st.caption("🧠 Multi-agent orchestration · collaborative student OS")
    with col2:
        if any(s.get("state") == "running" for s in agent_status.values() if isinstance(s, dict)):
            st.markdown(
                '<span style="color:#34d399;font-size:0.75rem;font-weight:600;">● LIVE</span>',
                unsafe_allow_html=True
            )

    # Agent grid with live states
    cols = st.columns(min(len(AGENTS), 6))
    
    for col, meta in zip(cols, AGENTS):
        info = agent_status.get(meta.key, {}) if agent_status else {}
        state = info.get("state", "pending") if isinstance(info, dict) else "pending"
        
        # Auto-mark activated agents as success if still pending
        if meta.key in activated and state == "pending":
            state = "success"
        
        style = _STATE_STYLES.get(state, _STATE_STYLES["pending"])
        narrative = _AGENT_LABELS.get(meta.key, meta.description)
        detail = info.get("detail", "") if isinstance(info, dict) else ""
        
        with col:
            _render_agent_node(meta, state, style, narrative, detail)

    # Execution pipeline visualization
    if activated:
        st.markdown("---")
        _render_execution_pipeline(activated, agent_status)

    st.markdown("</div>", unsafe_allow_html=True)


def _render_agent_node(meta: Any, state: str, style: dict, narrative: str, detail: str) -> None:
    """Render individual agent node with state styling."""
    animation = "pulse 1.5s ease-in-out infinite" if state == "running" else "none"
    
    st.markdown(
        f'<div class="cos-agent-node" style="border-color:{style["color"]}55;'
        f'box-shadow:0 0 16px {style["glow"]};animation:{animation};">'
        f'<div style="font-size:1.5rem">{style["icon"]}</div>'
        f'<div style="font-size:0.75rem;font-weight:600;color:#e2e8f0;margin-top:0.25rem">{meta.name}</div>'
        f'<div style="font-size:0.65rem;color:{style["color"]};font-weight:500;margin-top:0.15rem">{state.upper()}</div>'
        f'<div style="font-size:0.6rem;color:#64748b;margin-top:0.3rem;line-height:1.2">{narrative[:40]}...</div>'
        f'</div>',
        unsafe_allow_html=True,
    )
    
    if detail and state == "error":
        st.caption(f"⚠️ {detail[:30]}...")


def _render_execution_pipeline(activated: list[str], agent_status: dict) -> None:
    """Render execution pipeline with dependency visualization."""
    st.caption("**Execution pipeline:**")
    
    # Create pipeline visualization
    pipeline_html = '<div class="pipeline-wrap">'
    
    for i, agent_key in enumerate(activated):
        info = agent_status.get(agent_key, {}) if agent_status else {}
        state = info.get("state", "success") if isinstance(info, dict) else "success"
        style = _STATE_STYLES.get(state, _STATE_STYLES["pending"])
        
        # Add arrow between nodes
        if i > 0:
            pipeline_html += '<div style="color:#64748b;font-size:1.2rem;margin:0 0.25rem;">→</div>'
        
        pipeline_html += f'''
        <div class="pipeline-node {state}" style="--node-color:{style["color"]};--node-glow:{style["glow"]};">
            <div class="pipeline-icon">{style["icon"]}</div>
            <div class="pipeline-label">{agent_key.title()}</div>
        </div>
        '''
    
    pipeline_html += '</div>'
    st.markdown(pipeline_html, unsafe_allow_html=True)
    
    # Collaboration summary
    if len(activated) > 1:
        st.caption(
            f"🤝 {len(activated)} agents collaborating · "
            f"{sum(1 for s in agent_status.values() if isinstance(s, dict) and s.get('state') == 'success')} completed"
        )


def render_orchestration_timeline(agent_status: dict, activated: list[str]) -> None:
    """Render timeline view of agent execution with timestamps."""
    if not activated:
        return
    
    st.markdown('<div class="cos-glass-card">', unsafe_allow_html=True)
    st.markdown("### ⏱️ Execution Timeline")
    
    for i, agent_key in enumerate(activated):
        info = agent_status.get(agent_key, {}) if agent_status else {}
        state = info.get("state", "success") if isinstance(info, dict) else "success"
        style = _STATE_STYLES.get(state, _STATE_STYLES["pending"])
        
        with st.container(border=True):
            col1, col2, col3 = st.columns([0.1, 0.7, 0.2])
            with col1:
                st.markdown(f'<div style="font-size:1.2rem">{style["icon"]}</div>', unsafe_allow_html=True)
            with col2:
                st.markdown(f"**{agent_key.title()}**")
                detail = info.get("detail", "") if isinstance(info, dict) else ""
                if detail:
                    st.caption(detail[:60])
            with col3:
                st.markdown(
                    f'<span style="color:{style["color"]};font-weight:600;font-size:0.75rem;">{state.upper()}</span>',
                    unsafe_allow_html=True
                )
    
    st.markdown("</div>", unsafe_allow_html=True)
