"""Interactive Folium maps for Housing and Travel modules."""

from __future__ import annotations

from typing import Any

import streamlit as st

from app.services.map_preview import (
    build_housing_map,
    build_travel_map,
    coords_for_label,
)


def _render_folium(m, height: int = 420) -> None:
    if m is None:
        st.warning("Map temporarily unavailable — set city in profile and re-run agents.")
        return
    try:
        from streamlit_folium import st_folium
        st_folium(m, width=None, height=height, returned_objects=[])
    except ImportError:
        import streamlit.components.v1 as components
        components.html(m._repr_html_(), height=height, scrolling=True)
    except Exception:
        st.caption("Interactive map could not load. Use Google Maps buttons below.")


def render_housing_map(housing: dict, height: int = 400) -> None:
    dest = housing.get("destination") or {}
    listings = housing.get("listings") or []
    m = build_housing_map(dest, listings, transport=housing.get("transport_hubs"))
    if m is None and dest.get("name"):
        coords = coords_for_label(str(dest.get("name")))
        if coords:
            dest = {**dest, "lat": coords[0], "lon": coords[1]}
            m = build_housing_map(dest, listings)
    _render_folium(m, height)


def render_travel_map(travel: dict, height: int = 440) -> None:
    m = build_travel_map(
        travel.get("origin"),
        travel.get("trip_hub") or {"name": travel.get("destination")},
        stays=travel.get("stays"),
        transport_hubs=travel.get("transport_hubs"),
        attractions=travel.get("attractions"),
    )
    _render_folium(m, height)

    meta = travel.get("route_meta") or {}
    if meta:
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Distance", f"{meta.get('distance_km', '—')} km")
        c2.metric("ETA", meta.get("eta_text", "—"))
        c3.metric("Mode", meta.get("transport_mode", "—"))
        c4.metric("Safety", f"{travel.get('safety_score', '—')}/10")
