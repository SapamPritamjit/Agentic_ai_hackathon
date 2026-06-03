"""Single source of truth for CampusOS sidebar navigation."""

from __future__ import annotations

import streamlit as st

NAV_GROUPS: dict[str, list[str]] = {
    "Core": ["Dashboard", "Command Center"],
    "Modules": ["Housing", "Career", "Academic", "Finance", "Government", "Travel"],
    "Intelligence": ["Memory Hub", "AI Insights", "Actions"],
    "System": ["Settings"],
}

ALL_PAGES: list[str] = [p for pages in NAV_GROUPS.values() for p in pages]

DEFAULT_PAGE = "Command Center"


def init_nav_state() -> None:
    if "nav_page" not in st.session_state or st.session_state.nav_page not in ALL_PAGES:
        st.session_state.nav_page = DEFAULT_PAGE


def render_sidebar_nav() -> str:
    """
    Button-based nav: sets st.session_state.nav_page and reruns immediately.
    Avoids multiple st.radio widgets fighting over selection.
    """
    init_nav_state()
    current: str = st.session_state.nav_page

    for group, pages in NAV_GROUPS.items():
        expanded = current in pages
        with st.expander(group, expanded=expanded):
            for page in pages:
                is_active = page == current
                if st.button(
                    page,
                    key=f"nav_btn_{page}",
                    use_container_width=True,
                    type="primary" if is_active else "secondary",
                ):
                    if page != current:
                        st.session_state.nav_page = page
                        st.rerun()

    return st.session_state.nav_page
