"""Streamlit session state bootstrap."""

from __future__ import annotations

import os

import streamlit as st

from memory.store import CampusOSStore


def _profile_fingerprint(city, university, course, budget) -> str:
    return f"{city}|{university}|{course}|{budget}"


def init_session() -> None:
    defaults = {
        "api_url": os.getenv("CAMPUSOS_API_URL", "local"),
        "user_id": "student_001",
        "nav_page": "Command Center",
        "demo_mode": False,
        "groq_model": "auto",
        "show_raw": False,
        "compact_ui": False,
        "last_result": None,
        "last_formatted": None,
        "store": None,
        "profile_city": "",
        "profile_university": "",
        "profile_course": "",
        "profile_budget": 0,
        "_context_fp": "",
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v
    if st.session_state.store is None:
        st.session_state.store = CampusOSStore()

    _load_profile_from_store()


def _load_profile_from_store() -> None:
    store = st.session_state.store
    uid = st.session_state.user_id
    prof = store.get_profile(uid) if store else {}
    if prof:
        st.session_state.profile_city = prof.get("city") or ""
        st.session_state.profile_university = prof.get("university") or ""
        st.session_state.profile_course = prof.get("course") or ""
        st.session_state.profile_budget = int(prof.get("monthly_budget") or 0)

    fp = _profile_fingerprint(
        st.session_state.profile_city,
        st.session_state.profile_university,
        st.session_state.profile_course,
        st.session_state.profile_budget,
    )
    if st.session_state.get("_context_fp") and st.session_state._context_fp != fp:
        st.session_state.last_formatted = None
        st.session_state.last_result = None
    st.session_state._context_fp = fp


def sync_profile_fingerprint() -> None:
    fp = _profile_fingerprint(
        st.session_state.get("profile_city", ""),
        st.session_state.get("profile_university", ""),
        st.session_state.get("profile_course", ""),
        st.session_state.get("profile_budget", 0),
    )
    if st.session_state.get("_context_fp") and st.session_state._context_fp != fp:
        st.session_state.last_formatted = None
        st.session_state.last_result = None
    st.session_state._context_fp = fp
