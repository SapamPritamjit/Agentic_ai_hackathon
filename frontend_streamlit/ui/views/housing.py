"""Housing tab — listings, map, compare mode."""

import streamlit as st

from services.narrative import housing_intro
from ui.context_banner import render_ai_banner
from ui.maps import render_housing_map
from ui.primitives import render_empty_state, render_section_header
from ui.views.housing_listing import render_listing_card


def render_housing_tab(formatted: dict) -> None:
    h = formatted.get("housing") or {}
    render_section_header("Housing", "PG / hostel options near campus", "🏠")
    render_ai_banner(housing_intro(formatted), "info")

    if h.get("area_overview"):
        st.markdown(h["area_overview"])

    dest = h.get("destination") or {}
    listings = h.get("listings") or []

    if not listings:
        render_empty_state(
            "No housing listings yet.",
            "Mention hostel/PG and set university + city in your profile.",
        )
        return

    try:
        render_section_header("Campus map", "Listings, commute routes & transport", "🗺")
        render_housing_map(h)
    except Exception:
        st.warning("Map temporarily unavailable. Listings and routes below still work.")

    if dest.get("name"):
        st.caption(f"🎓 Campus: **{dest['name']}**")

    compare_mode = st.toggle("Compare mode (side-by-side top picks)", value=False, key="housing_compare")

    sorted_listings = sorted(listings, key=lambda x: (x.get("distance_km") or 99, -(x.get("rating") or 0)))

    if compare_mode and len(sorted_listings) >= 2:
        cols = st.columns(min(3, len(sorted_listings)))
        for col, item in zip(cols, sorted_listings[:3]):
            with col:
                render_listing_card(item, dest, key_suffix=f"cmp_{item.get('name','')[:8]}")
    else:
        for i, item in enumerate(sorted_listings[:3]):
            render_listing_card(item, dest, key_suffix=str(i))
        if len(sorted_listings) > 3:
            with st.expander(f"More listings ({len(sorted_listings) - 3})", expanded=False):
                for i, item in enumerate(sorted_listings[3:]):
                    render_listing_card(item, dest, key_suffix=f"x{i}")

    if h.get("booking_checklist"):
        with st.expander("Booking checklist", expanded=False):
            for c in h["booking_checklist"]:
                st.markdown(f"- {c}")

    if h.get("commute_tips"):
        with st.expander("Commute tips", expanded=False):
            for tip in h["commute_tips"]:
                st.caption(tip)
