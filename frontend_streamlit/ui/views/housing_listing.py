"""Housing listing card with safety, ratings, and safe map actions."""

from __future__ import annotations

import streamlit as st

from services.safe_ui import safe_action_row, valid_url
from ui.primitives import render_chips


def render_listing_card(item: dict, campus: dict | None = None, key_suffix: str = "0") -> None:
    campus = campus or {}
    route = item.get("route") or {}
    dist = item.get("distance_km") or route.get("distance_km")
    walk = item.get("walk_minutes") or route.get("duration_text", "")
    safety = item.get("safety_score")
    rating = item.get("rating")

    with st.container(border=True):
        c_title, c_badges = st.columns([3, 1])
        with c_title:
            st.subheader(item.get("name", "Option"))
        with c_badges:
            if rating:
                st.metric("Rating", f"⭐ {rating}/5")
            if safety:
                st.caption(f"Safety {safety}/10")

        chips = []
        if item.get("type"):
            chips.append(item["type"].upper())
        if item.get("metro_nearby"):
            chips.append("Near metro")
        if safety and safety >= 8:
            chips.append("High safety")
        if chips:
            render_chips(chips, "success" if safety and safety >= 8 else "info")

        st.markdown(
            f'<p class="cos-wrap-text">'
            f'<b>Area:</b> {item.get("area", "—")} · <b>Rent:</b> {item.get("rent_inr", "—")}<br/>'
            f'<b>Commute:</b> {dist or "—"} km'
            f"{' · ~{walk} min walk' if walk else ''}"
            f"{' · ' + item.get('food_access', '') if item.get('food_access') else ''}</p>",
            unsafe_allow_html=True,
        )
        if item.get("safety_tip"):
            st.caption(f" {item['safety_tip']}")

        lat, lon = item.get("lat"), item.get("lon")
        maps_url = item.get("view_route_url") or route.get("google_maps_url")
        view_map = f"https://www.google.com/maps/search/?api=1&query={lat},{lon}" if lat and lon else maps_url
        clat, clon = campus.get("lat"), campus.get("lon")
        essentials = (
            f"https://www.google.com/maps/search/grocery+store/@{clat},{clon},15z"
            if clat and clon else None
        )

        safe_action_row(
            [
                ("View on Map", view_map if valid_url(view_map) else None),
                ("Route to Campus", maps_url),
                ("Nearby Essentials", essentials),
            ],
            key_suffix,
        )
