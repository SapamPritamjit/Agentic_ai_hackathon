"""Reusable UI primitives — framework-agnostic shapes for future React migration."""

from __future__ import annotations

from typing import Any, Iterable

import pandas as pd
import plotly.express as px
import streamlit as st
import streamlit.components.v1 as components

_FLOW_ICONS = ("🔐", "📄", "📋", "✅", "🎯", "📬")
_FLOW_ACTIONS = (
    ("Open NSP Portal", "apply_url"),
    ("Download Forms", "pdf_url"),
    ("View Required Documents", "pdf_url"),
    ("Track Application", "track_url"),
)


def _valid_url(url: Any) -> bool:
    return bool(url and isinstance(url, str) and url.strip().lower().startswith("http"))


def render_section_header(title: str, subtitle: str = "", icon: str = "") -> None:
    label = f"{icon} {title}".strip() if icon else title
    st.markdown(f'<p class="cos-section-title">{label}</p>', unsafe_allow_html=True)
    if subtitle:
        st.caption(subtitle)


def render_wrapped_block(label: str, value: Any) -> None:
    """Metric-style block with full text wrapping (no Streamlit truncation)."""
    safe_val = "—" if value is None or value == "" else str(value)
    st.markdown(
        f'<div class="cos-metric-card cos-wrap-text">'
        f'<div class="cos-metric-label">{label}</div>'
        f'<div class="cos-metric-value">{safe_val}</div></div>',
        unsafe_allow_html=True,
    )


def render_chip(label: str, variant: str = "default") -> str:
    cls = "cos-chip"
    if variant in ("success", "warn", "info", "danger"):
        cls += f" cos-chip--{variant}"
    return f'<span class="{cls}">{label}</span>'


def render_chips(items: Iterable[str], variant: str = "default") -> None:
    tags = [render_chip(str(x), variant) for x in items if x]
    if tags:
        st.markdown(" ".join(tags), unsafe_allow_html=True)


def render_metric_row(metrics: list[dict[str, Any]], wrap: bool = False) -> None:
    """metrics: [{label, value, delta?, help?}]"""
    if not metrics:
        return
    cols = st.columns(len(metrics))
    for col, m in zip(cols, metrics):
        with col:
            if wrap:
                render_wrapped_block(m.get("label", ""), m.get("value", "—"))
            else:
                st.metric(
                    label=m.get("label", ""),
                    value=m.get("value", "—"),
                    delta=m.get("delta"),
                    help=m.get("help"),
                )


def render_card(title: str = "", body_fn=None, border: bool = True) -> None:
    container = st.container(border=border)
    with container:
        if title:
            st.subheader(title)
        if body_fn:
            body_fn()


def render_timeline(items: list[dict[str, Any]], title_key: str = "title", body_key: str = "body") -> None:
    """Vertical timeline: [{title, body, badge?}]"""
    for i, item in enumerate(items):
        badge = item.get("badge", f"Step {i + 1}")
        with st.expander(f"{badge} · {item.get(title_key, 'Item')}", expanded=(i == 0)):
            st.markdown(item.get(body_key, item.get("description", "")))


def _normalize_flow_step(step: Any, index: int) -> dict[str, Any]:
    if isinstance(step, dict):
        return {
            "title": step.get("title") or step.get("name") or f"Step {index + 1}",
            "body": step.get("body") or step.get("description", ""),
            "icon": step.get("icon") or _FLOW_ICONS[index % len(_FLOW_ICONS)],
            "action_label": step.get("action_label"),
            "action_url": step.get("action_url"),
        }
    text = str(step).strip()
    return {
        "title": text or f"Step {index + 1}",
        "body": "",
        "icon": _FLOW_ICONS[index % len(_FLOW_ICONS)],
        "action_label": None,
        "action_url": None,
    }


def render_application_flow(
    steps: list[Any],
    portal_urls: dict[str, str] | None = None,
    session_key: str = "gov_flow_done",
) -> None:
    """Modern scholarship application timeline with progress and per-step actions."""
    if not steps:
        return

    portal = portal_urls or {}
    done_set: set[int] = st.session_state.setdefault(session_key, set())
    if not isinstance(done_set, set):
        done_set = set(done_set)
        st.session_state[session_key] = done_set

    normalized = [_normalize_flow_step(s, i) for i, s in enumerate(steps)]
    completed_count = sum(1 for i in range(len(normalized)) if i in done_set)
    progress_pct = completed_count / max(len(normalized), 1)
    st.progress(progress_pct, text=f"{completed_count}/{len(normalized)} steps completed")
    st.markdown('<div class="cos-flow-wrap cos-wrap-text">', unsafe_allow_html=True)

    for i, step in enumerate(normalized):
        is_done = i in done_set
        is_active = i == completed_count and not is_done
        state_cls = "done" if is_done else ("active" if is_active else "")
        st.markdown(
            f'<div class="cos-flow-step {state_cls}">'
            f'<div class="cos-flow-badge">{i + 1}</div>'
            f'<div class="cos-flow-body">'
            f'<div class="cos-flow-title"><span class="cos-flow-icon">{step["icon"]}</span>'
            f'{step["title"]}</div>',
            unsafe_allow_html=True,
        )
        if step.get("body"):
            st.markdown(f'<div class="cos-flow-desc">{step["body"]}</div>', unsafe_allow_html=True)

        action_label = step.get("action_label")
        action_url = step.get("action_url")
        if not _valid_url(action_url) and i < len(_FLOW_ACTIONS):
            fallback_label, url_key = _FLOW_ACTIONS[i]
            action_label = action_label or fallback_label
            action_url = portal.get(url_key)

        c1, c2 = st.columns([0.72, 0.28])
        with c1:
            if _valid_url(action_url) and action_label:
                st.link_button(action_label, action_url, use_container_width=True)
        with c2:
            checked = st.checkbox(
                "Done",
                value=is_done,
                key=f"{session_key}_{i}",
                label_visibility="collapsed",
            )
            if checked:
                done_set.add(i)
            elif i in done_set:
                done_set.discard(i)

        st.markdown("</div></div>", unsafe_allow_html=True)

    st.markdown("</div>", unsafe_allow_html=True)

    st.markdown("**Quick actions**")
    quick = [
        ("Open NSP Portal", portal.get("apply_url")),
        ("Download Forms", portal.get("pdf_url")),
        ("View Required Documents", portal.get("pdf_url")),
    ]
    actions = [(label, url) for label, url in quick if _valid_url(url)]
    if actions:
        cols = st.columns(len(actions))
        for col, (label, url) in zip(cols, actions):
            with col:
                st.link_button(label, url, use_container_width=True)


def render_route_button(item: dict, label: str = "View Route") -> None:
    url = item.get("view_route_url") or (item.get("route") or {}).get("google_maps_url")
    src = item.get("route_source") or (item.get("route") or {}).get("source")
    dst = item.get("route_destination") or (item.get("route") or {}).get("destination")
    if src and dst:
        st.caption(f"📍 {src.get('name', 'From')} → {dst.get('name', 'To')}")
    if url:
        st.link_button(label, url, use_container_width=True)
    html = item.get("map_preview_html")
    if html:
        with st.expander("Map preview", expanded=False):
            components.html(html, height=300)


def render_travel_map_section(travel: dict) -> None:
    """Interactive trip map with external navigation CTAs."""
    from ui.maps import render_travel_map
    render_travel_map(travel)
    dest = travel.get("destination", "Trip")
    origin = travel.get("origin") or {}
    trip_hub = travel.get("trip_hub") or {"name": dest}
    stays = travel.get("stays") or []
    hubs = travel.get("transport_hubs") or []

    maps_search = travel.get("google_maps_url")
    if not _valid_url(maps_search):
        from app.services.map_preview import coords_for_label
        coords = coords_for_label(str(dest))
        if coords:
            maps_search = f"https://www.google.com/maps/search/?api=1&query={coords[0]},{coords[1]}"

    route_url = travel.get("view_route_url")
    if not _valid_url(route_url):
        first_stay = next((s for s in stays if _valid_url(s.get("view_route_url"))), None)
        route_url = first_stay.get("view_route_url") if first_stay else None

    hostel_query = travel.get("nearby_hostels_url")
    if not _valid_url(hostel_query) and _valid_url(maps_search):
        hostel_query = maps_search.replace("/search/", "/search/") + (
            "" if "hostel" in str(maps_search).lower() else ""
        )
    if not _valid_url(hostel_query):
        from app.services.map_preview import coords_for_label
        coords = coords_for_label(str(dest))
        if coords:
            hostel_query = (
                f"https://www.google.com/maps/search/hostels/@{coords[0]},{coords[1]},13z"
            )

    btns = [
        ("Open in Google Maps", maps_search),
        ("View Route", route_url),
        ("Nearby Hostels", hostel_query),
    ]
    actions = [(label, url) for label, url in btns if _valid_url(url)]
    if actions:
        cols = st.columns(len(actions))
        for col, (label, url) in zip(cols, actions):
            with col:
                st.link_button(label, url, use_container_width=True)

    if origin.get("name") or trip_hub.get("name"):
        st.caption(
            f"🧭 {origin.get('name', 'Origin')} → {trip_hub.get('name', dest)}"
            + (f" · {len(stays)} stay marker(s)" if stays else "")
        )
    if hubs:
        render_chips([h.get("name", "Hub") for h in hubs if h.get("name")], "info")


def render_budget_chart(budget: dict[str, float], title: str = "Monthly allocation") -> None:
    numeric = {k: v for k, v in budget.items() if isinstance(v, (int, float)) and v > 0}
    if not numeric:
        st.caption("No budget breakdown available.")
        return
    df = pd.DataFrame({"Category": list(numeric.keys()), "Amount": list(numeric.values())})
    fig = px.pie(
        df,
        names="Category",
        values="Amount",
        title=title,
        hole=0.42,
        color_discrete_sequence=px.colors.sequential.Purples_r,
    )
    fig.update_layout(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font_color="#e5e7eb",
        showlegend=True,
        legend=dict(orientation="h", y=-0.12),
    )
    st.plotly_chart(fig, use_container_width=True)


def render_empty_state(message: str, hint: str = "", icon: str = "📭") -> None:
    st.markdown(
        f'<div class="cos-glass-card cos-wrap-text cos-section-gap">'
        f'<p style="margin:0;font-weight:600;">{icon} {message}</p>'
        f'<p style="margin:0.35rem 0 0;color:#94a3b8;font-size:0.9rem;">{hint}</p></div>',
        unsafe_allow_html=True,
    )


def render_agent_status_chips(agent_status: dict) -> None:
    styles = {
        "pending": ("#6b7280", "⏳"),
        "running": ("#f59e0b", "🔄"),
        "success": ("#10b981", "✅"),
        "error": ("#ef4444", "❌"),
    }
    if not agent_status:
        return
    render_section_header("Agent pipeline", "Live execution status")
    cols = st.columns(min(len(agent_status), 6) or 1)
    for idx, (agent, info) in enumerate(agent_status.items()):
        state = info.get("state", "pending") if isinstance(info, dict) else "pending"
        color, icon = styles.get(state, ("#6b7280", "•"))
        detail = (info.get("detail") or "") if isinstance(info, dict) else ""
        with cols[idx % len(cols)]:
            st.markdown(
                f"<span style='color:{color};font-weight:600'>{icon} {agent}</span>",
                unsafe_allow_html=True,
            )
            if detail:
                st.caption(detail[:80])
