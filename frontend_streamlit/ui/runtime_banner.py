"""Runtime mode indicator — demo vs live AI with model visibility."""

from __future__ import annotations

import streamlit as st

from services.api_client import CampusOSClient


def render_runtime_banner() -> None:
    """Render runtime banner with detailed visibility badges."""
    demo = bool(st.session_state.get("demo_mode"))
    result = st.session_state.get("last_result") or {}
    ran_demo = result.get("demo_mode", demo)
    
    # Get runtime status from result if available
    runtime_status = result.get("runtime_status", {})
    data_source = runtime_status.get("data_source", "demo_runtime" if demo else "live_api")
    model_size = runtime_status.get("model_size", "small" if demo else "large")
    latency = runtime_status.get("average_latency_ms", 0)
    
    # Get provider info from LLM providers endpoint if available
    provider_info = {}
    try:
        client = CampusOSClient(st.session_state.api_url)
        provider_health = client.get_providers_health()
        provider_info = provider_health or {}
    except Exception:
        pass
    
    active_provider = provider_info.get("active_provider", "unknown")
    provider_stats = provider_info.get("provider_stats", [])

    # Determine primary status
    if demo:
        label = "DEMO RUNTIME"
        desc = "Real API · lightweight models · fast response"
        css = "cos-runtime-demo"
        icon = "🧪"
    elif result:
        label = "LIVE API"
        desc = f"Production runtime · {result.get('elapsed_seconds', '?')}s · {len(result.get('agents_activated', []))} agents"
        css = "cos-runtime-live"
        icon = "⚡"
    else:
        label = "READY"
        desc = "Run Command Center to activate multi-agent pipeline"
        css = "cos-runtime-idle"
        icon = "○"

    if ran_demo and not demo:
        desc = "Last result from demo session — toggle Demo mode for consistency"

    # Check runtime health. In Streamlit-local mode this does not require a separate API server.
    api_ok = False
    runtime_label = "RUNTIME"
    try:
        health = CampusOSClient(st.session_state.api_url).health()
        api_ok = health.get("status") == "healthy"
        runtime_label = "LOCAL" if health.get("runtime") == "streamlit-local" else "API"
    except Exception:
        pass

    # Build status badges
    badges = []
    
    # Data source badge
    source_badges = {
        "live_api": ("LIVE API", "#34d399"),
        "demo_runtime": ("DEMO RUNTIME", "#fbbf24"),
        "mock_fallback": ("MOCK FALLBACK", "#f87171"),
        "offline_cache": ("OFFLINE CACHE", "#94a3b8"),
    }
    source_label, source_color = source_badges.get(data_source, ("UNKNOWN", "#64748b"))
    badges.append(f'<span style="background:rgba({int(source_color[1:3],16)},{int(source_color[3:5],16)},{int(source_color[5:7],16)},0.2);color:{source_color};padding:2px 8px;border-radius:4px;font-size:0.65rem;font-weight:600;">{source_label}</span>')
    
    # Active provider badge
    if active_provider and active_provider != "unknown":
        provider_color = "#34d399" if active_provider == "groq" else "#94a3b8"
        badges.append(f'<span style="background:rgba({int(provider_color[1:3],16)},{int(provider_color[3:5],16)},{int(provider_color[5:7],16)},0.2);color:{provider_color};padding:2px 8px;border-radius:4px;font-size:0.65rem;font-weight:600;">{active_provider.upper()}</span>')
    
    # Model size badge
    size_badges = {
        "small": ("8B MODEL", "#60a5fa"),
        "medium": ("30B MODEL", "#a78bfa"),
        "large": ("70B MODEL", "#f472b6"),
    }
    size_label, size_color = size_badges.get(model_size, ("UNKNOWN", "#64748b"))
    badges.append(f'<span style="background:rgba({int(size_color[1:3],16)},{int(size_color[3:5],16)},{int(size_color[5:7],16)},0.2);color:{size_color};padding:2px 8px;border-radius:4px;font-size:0.65rem;font-weight:600;">{size_label}</span>')
    
    # API status badge
    api_color = "#34d399" if api_ok else "#f87171"
    api_label = f"{runtime_label} ONLINE" if api_ok else f"{runtime_label} OFFLINE"
    badges.append(f'<span style="background:rgba({int(api_color[1:3],16)},{int(api_color[3:5],16)},{int(api_color[5:7],16)},0.2);color:{api_color};padding:2px 8px;border-radius:4px;font-size:0.65rem;font-weight:600;">{api_label}</span>')
    
    # Latency badge if available
    if latency > 0:
        latency_color = "#34d399" if latency < 1000 else "#fbbf24" if latency < 2000 else "#f87171"
        badges.append(f'<span style="background:rgba({int(latency_color[1:3],16)},{int(latency_color[3:5],16)},{int(latency_color[5:7],16)},0.2);color:{latency_color};padding:2px 8px;border-radius:4px;font-size:0.65rem;font-weight:600;">{latency:.0f}ms</span>')
    
    # Fallback indicator if any provider has fallback_used
    for stat in provider_stats:
        if stat.get("circuit_breaker_state") == "open":
            badges.append(f'<span style="background:rgba(248,113,113,0.2);color:#f87171;padding:2px 8px;border-radius:4px;font-size:0.65rem;font-weight:600;">CIRCUIT OPEN</span>')
            break

    badges_html = " ".join(badges)

    st.markdown(
        f'<div class="cos-runtime-bar {css}">'
        f'<span class="cos-runtime-icon">{icon}</span> '
        f"<b>{label}</b> · <span>{desc}</span> · "
        f"{badges_html}"
        f"</div>",
        unsafe_allow_html=True,
    )
