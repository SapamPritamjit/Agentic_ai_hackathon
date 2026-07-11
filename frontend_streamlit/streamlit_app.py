"""
CampusOS — single-entry AI OS (run: streamlit run streamlit_app.py)
"""

import hashlib
import os
import sys

import streamlit as st


def _load_streamlit_secrets() -> None:
    """Expose Streamlit Cloud secrets as env vars before backend modules load."""
    try:
        secrets = dict(st.secrets)
    except Exception:
        return

    for key, value in secrets.items():
        if not isinstance(value, dict) and key not in os.environ:
            os.environ[key] = str(value)
        elif isinstance(value, dict):
            for nested_key, nested_value in value.items():
                env_key = str(nested_key).upper()
                if env_key not in os.environ:
                    os.environ[env_key] = str(nested_value)


_load_streamlit_secrets()

_ROOT = os.path.dirname(os.path.abspath(__file__))
_REPO = os.path.dirname(_ROOT)
for _p in (_ROOT, _REPO):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from agents.registry import AGENTS
from services.api_client import CampusOSClient, empty_formatted
from state.session import init_session
from ui.router import render_page
from ui.runtime_banner import render_runtime_banner
from ui.sidebar_nav import init_nav_state, render_sidebar_nav
from ui.theme import inject_theme

GROQ_MODEL_CHOICES = {
    "auto": "Auto - agent optimized",
    "llama-3.1-8b-instant": "Llama 3.1 8B Instant - fast",
    "llama3-8b-8192": "Llama 3 8B 8192 - classic",
    "gemma2-9b-it": "Gemma2 9B - small",
    "mixtral-8x7b-32768": "Mixtral 8x7B - wider context",
    "llama-3.3-70b-versatile": "Llama 3.3 70B - stronger reasoning",
}

# —— Single app entry: no multipage pages/ folder ——
st.set_page_config(
    page_title="CampusOS",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded",
)

inject_theme()
init_session()
init_nav_state()
if st.session_state.get("compact_ui"):
    st.markdown("<script>document.body.classList.add('compact-ui')</script>", unsafe_allow_html=True)

# —— Sidebar (only navigation system) ——
with st.sidebar:
    st.markdown("### 🎓 CampusOS")
    st.caption("AI OS for Student Life")
    st.session_state.api_url = st.text_input(
        "Runtime",
        value=st.session_state.api_url,
        help="Use 'local' for Streamlit deployment, or a FastAPI URL for split hosting.",
    ).strip().rstrip("/")
    new_uid = st.text_input("User ID", value=st.session_state.user_id)
    if new_uid != st.session_state.user_id:
        st.session_state.user_id = new_uid
        from state.session import _load_profile_from_store
        _load_profile_from_store()
    st.session_state.demo_mode = st.toggle(
        "Demo mode",
        value=st.session_state.demo_mode,
        help="Simulated data — no live LLM calls",
    )
    model_ids = list(GROQ_MODEL_CHOICES)
    current_model = st.session_state.get("groq_model", "auto")
    if current_model not in model_ids:
        model_ids.append(current_model)
        GROQ_MODEL_CHOICES[current_model] = f"{current_model} - custom"
    st.session_state.groq_model = st.selectbox(
        "Groq model",
        model_ids,
        index=model_ids.index(current_model),
        format_func=lambda model_id: GROQ_MODEL_CHOICES.get(model_id, model_id),
        help="Choose Auto or force all agents to use one Groq model.",
    )
    st.session_state.compact_ui = st.toggle("Compact UI", value=st.session_state.get("compact_ui", False))
    st.session_state.show_raw = st.toggle("Developer JSON", value=st.session_state.show_raw)
    st.caption("🧪 Demo = simulated · ⚡ Live = real agents when API + keys configured")
    st.markdown("---")
    render_sidebar_nav()
    st.markdown("---")
    st.markdown("**Agents**")
    for a in AGENTS:
        st.caption(f"{a.icon} {a.name}")
    try:
        h = CampusOSClient(st.session_state.api_url).health()
        st.success(f"● {h.get('status', 'ok')} ({h.get('runtime', 'api')})")
    except Exception:
        st.error("● CampusOS runtime offline")

# —— Restore cached run if profile fingerprint matches ——
if st.session_state.last_formatted is None:
    cached = st.session_state.store.get_latest_formatted(st.session_state.user_id)
    if cached:
        prof = st.session_state.store.get_profile(st.session_state.user_id)
        if prof.get("city"):
            fp_raw = (
                f"{st.session_state.user_id}|{prof.get('city','')}|{prof.get('university','')}|"
                f"{prof.get('course','')}|{prof.get('monthly_budget','')}"
            )
            expected = hashlib.sha256(fp_raw.encode()).hexdigest()[:16]
            if not cached.get("context_fingerprint") or cached.get("context_fingerprint") == expected:
                st.session_state.last_formatted = cached

render_runtime_banner()

# —— Main content (router only) ——
st.markdown(
    '<div class="hero"><h1>CampusOS</h1>'
    "<p>Personal AI command center · Housing · Career · Academics · Finance · Travel</p></div>",
    unsafe_allow_html=True,
)

page = st.session_state.nav_page
formatted = st.session_state.last_formatted or empty_formatted()
result = st.session_state.last_result
uid = st.session_state.user_id

render_page(page, formatted, result, uid)
