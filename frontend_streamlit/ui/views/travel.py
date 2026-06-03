"""Travel tab — AI Travel Planner with interactive maps."""

import streamlit as st

from services.narrative import travel_intro
from ui.context_banner import render_ai_banner
from ui.maps import render_travel_map
from ui.primitives import (
    render_budget_chart,
    render_chips,
    render_empty_state,
    render_metric_row,
    render_section_header,
    render_timeline,
    render_wrapped_block,
)


def _has_trip(tr: dict) -> bool:
    return bool(tr and (tr.get("stays") or tr.get("itinerary") or tr.get("destination") or tr.get("budget_inr")))


def render_travel_tab(formatted: dict) -> None:
    tr = formatted.get("travel") or {}
    render_section_header("Travel", "AI Travel Planner", "✈️")

    if not _has_trip(tr):
        render_empty_state(
            "No travel plan yet.",
            "Try: Weekend trip near your city under ₹8000 with hostels and itinerary.",
            icon="✈️",
        )
        return

    render_ai_banner(travel_intro(formatted), "info")

    render_metric_row(
        [
            {"label": "Destination", "value": tr.get("destination", "—")},
            {"label": "Days", "value": tr.get("days", "—")},
            {"label": "Budget", "value": f"₹{tr.get('budget_inr', '—')}"},
        ],
        wrap=True,
    )

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Fare est.", f"₹{tr.get('fare_estimate_inr', '—')}")
    c2.metric("Safety", f"{tr.get('safety_score', '—')}/10")
    c3.metric("Weather", tr.get("weather_hint", "Check forecast")[:20])
    meta = tr.get("route_meta") or {}
    c4.metric("Distance", f"{meta.get('distance_km', '—')} km")

    render_section_header("Trip map", "Route · hubs · stays · attractions", "🗺")
    render_travel_map(tr)

    btns = [
        ("Open in Google Maps", tr.get("google_maps_url")),
        ("View Route", tr.get("view_route_url")),
        ("Nearby Hostels", tr.get("nearby_hostels_url")),
    ]
    valid = [(l, u) for l, u in btns if u and str(u).startswith("http")]
    if valid:
        cols = st.columns(len(valid))
        for col, (label, url) in zip(cols, valid):
            col.link_button(label, url, use_container_width=True)

    hubs = tr.get("transport_hubs") or []
    if hubs:
        render_chips([h.get("name", "Hub") for h in hubs], "info")

    split = tr.get("budget_split") or {}
    if split:
        with st.expander("Trip budget breakdown", expanded=False):
            c1, c2 = st.columns(2)
            with c1:
                render_budget_chart(
                    {k: float(v) for k, v in split.items() if isinstance(v, (int, float))},
                    "Allocation",
                )
            with c2:
                for k, v in split.items():
                    if isinstance(v, (int, float)):
                        render_wrapped_block(k.replace("_", " ").title(), f"₹{int(v):,}")

    stays = tr.get("stays") or []
    if stays:
        with st.expander(f"Where to stay ({len(stays)})", expanded=len(stays) <= 2):
            for stay in stays:
                with st.container(border=True):
                    st.subheader(stay.get("name", "Stay"))
                    st.caption(f"📍 {stay.get('area', '—')} · ₹{stay.get('price_per_night_inr', '—')}/night")
                    route = stay.get("route") or {}
                    if route.get("distance_km"):
                        st.caption(f"~{route['distance_km']} km · {route.get('duration_text', '')}")

    itinerary = tr.get("itinerary") or []
    if itinerary:
        with st.expander("Day-by-day itinerary", expanded=True):
            days = []
            for d in itinerary:
                if isinstance(d, dict):
                    n = d.get("day", len(days) + 1)
                    body = (
                        f"**Morning:** {d.get('morning', '—')}  \n"
                        f"**Afternoon:** {d.get('afternoon', '—')}  \n"
                        f"**Evening:** {d.get('evening', '—')}"
                    )
                    days.append({"title": f"Day {n}", "body": body, "badge": f"D{n}"})
            render_timeline(days)

    attractions = tr.get("attractions") or []
    if attractions:
        with st.expander("Top attractions", expanded=False):
            for a in attractions:
                st.markdown(f"**{a.get('name', 'Place')}** — ₹{a.get('entry_fee_inr', 0)} · {a.get('duration_hours', '?')}h")

    tips = tr.get("tips") or []
    if tips:
        with st.expander("Travel tips", expanded=False):
            for t in tips:
                st.markdown(f"- {t}")
