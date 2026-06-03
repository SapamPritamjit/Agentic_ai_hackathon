"""AI Insights — prioritized, confidence-tagged, anomaly-aware."""

import streamlit as st

from ui.primitives import render_section_header

_VARIANT = {"danger": "🔴", "warning": "🟠", "success": "🟢", "info": "🔵"}
_CONF = {"high": "High confidence", "medium": "Medium", "low": "Exploratory"}
_URGENCY = {"critical": "🚨 CRITICAL", "high": "⚡ HIGH", "normal": "📌 Normal", "low": "💤 Low"}


def render_insights_panel(insights: list[dict]) -> None:
    if not insights:
        st.caption("Run Command Center to generate cross-agent insights.")
        return

    # Group by priority and urgency
    critical = [i for i in insights if i.get("urgency") == "critical"]
    urgent = [i for i in insights if i.get("priority") == "high" and i.get("urgency") != "critical"]
    rest = [i for i in insights if i.get("priority") != "high" and i.get("urgency") != "critical"]

    st.markdown('<div class="glass" style="padding:0.75rem 1rem;margin-bottom:1rem;">', unsafe_allow_html=True)
    render_section_header(
        "AI Insights",
        f"{len(insights)} insights · {sum(1 for i in insights if i.get('anomaly_detected'))} anomalies detected",
        "✨"
    )

    # Critical insights (always expanded)
    for item in critical:
        _render_insight(item, expanded=True)

    # High priority insights
    for item in urgent:
        _render_insight(item, expanded=True)

    # Rest of insights
    if rest:
        with st.expander(f"More insights ({len(rest)})", expanded=False):
            for item in rest:
                _render_insight(item, expanded=False)

    st.markdown("</div>", unsafe_allow_html=True)


def _render_insight(item: dict, expanded: bool = False) -> None:
    icon = _VARIANT.get(item.get("type", "info"), "🔵")
    conf = _CONF.get(item.get("confidence", "medium"), "")
    urgency = _URGENCY.get(item.get("urgency", "normal"), "")
    anomaly = item.get("anomaly")
    actionable = item.get("actionable", False)
    action_hint = item.get("action_hint", "")
    
    pclass = {
        "high": "cos-priority-urgent",
        "medium": "cos-priority-medium",
        "low": "cos-priority-info",
    }.get(item.get("priority", "low"), "cos-priority-info")
    
    # Build metadata badges
    badges = []
    if urgency:
        badges.append(f'<span style="font-size:0.68rem;color:#f87171;font-weight:600;">{urgency}</span>')
    if conf:
        badges.append(f'<span style="font-size:0.68rem;color:#94a3b8;">· {conf}</span>')
    if anomaly:
        badges.append(f'<span style="font-size:0.68rem;color:#fbbf24;font-weight:600;">⚠️ Anomaly</span>')
    if actionable:
        badges.append(f'<span style="font-size:0.68rem;color:#34d399;font-weight:600;">✓ Actionable</span>')
    
    badge_html = " ".join(badges) if badges else ""
    
    st.markdown(
        f'<div class="cos-insight {pclass}">'
        f"<strong>{icon} {item.get('title', 'Insight')}</strong><br/>"
        f'<div style="margin:0.35rem 0;">{badge_html}</div>'
        f'<span style="color:#cbd5e1;font-size:0.92rem;line-height:1.4">{item.get("message", "")}</span>'
        f"</div>",
        unsafe_allow_html=True,
    )
    
    # Show anomaly details if present
    if anomaly and expanded:
        with st.expander("Anomaly details", expanded=False):
            st.caption(f"Type: {anomaly.get('type', 'Unknown')}")
            st.caption(f"Severity: {anomaly.get('severity', 'Unknown')}")
            st.caption(f"Details: {anomaly.get('message', 'No details')}")
    
    # Show action hint if actionable
    if actionable and action_hint:
        st.caption(f"💡 **Suggested action:** {action_hint}")
