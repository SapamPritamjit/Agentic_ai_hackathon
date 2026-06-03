"""Safe UI helpers — no raw tracebacks, resilient CTAs, loading states, retry logic."""

from __future__ import annotations

import logging
import time
from functools import wraps
from typing import Any, Callable

import streamlit as st

logger = logging.getLogger(__name__)


def valid_url(url: Any) -> bool:
    return bool(url and isinstance(url, str) and url.strip().lower().startswith("http"))


# Error classification for user-friendly messages
_ERROR_CATEGORIES = {
    "network": {
        "title": "Connection issue",
        "hint": "Check your internet connection and try again.",
        "icon": "🌐"
    },
    "api": {
        "title": "Service temporarily unavailable",
        "hint": "The AI service is busy. Please retry in a moment.",
        "icon": "⚙️"
    },
    "timeout": {
        "title": "Request timed out",
        "hint": "The operation took too long. Try with a simpler request.",
        "icon": "⏱️"
    },
    "validation": {
        "title": "Invalid input",
        "hint": "Please check your input and try again.",
        "icon": "⚠️"
    },
    "unknown": {
        "title": "Something went wrong",
        "hint": "An unexpected error occurred. Please try again.",
        "icon": "🔧"
    }
}


def _classify_error(exc: Exception) -> str:
    """Classify exception into user-friendly category."""
    exc_name = type(exc).__name__.lower()
    exc_msg = str(exc).lower()
    
    if "timeout" in exc_name or "timeout" in exc_msg:
        return "timeout"
    elif "connection" in exc_name or "network" in exc_msg or "http" in exc_name:
        return "network"
    elif "api" in exc_msg or "service" in exc_msg:
        return "api"
    elif "validation" in exc_msg or "invalid" in exc_msg or "value" in exc_name:
        return "validation"
    return "unknown"


def user_friendly_error(
    title: str = "Action temporarily unavailable",
    hint: str = "Please retry or use an alternate link below.",
    exc: Exception | None = None,
    show_retry: bool = True,
    retry_key: str = "retry_default",
) -> None:
    """Display user-friendly error with optional retry button."""
    category = _classify_error(exc) if exc else "unknown"
    error_info = _ERROR_CATEGORIES.get(category, _ERROR_CATEGORIES["unknown"])
    
    # Use provided title/hint or category defaults
    display_title = title if title != "Action temporarily unavailable" else error_info["title"]
    display_hint = hint if hint != "Please retry or use an alternate link below." else error_info["hint"]
    
    st.markdown(
        f'<div class="cos-error-card">'
        f'<div class="cos-error-icon">{error_info["icon"]}</div>'
        f'<div class="cos-error-content">'
        f'<div class="cos-error-title">{display_title}</div>'
        f'<div class="cos-error-hint">{display_hint}</div>'
        f'</div></div>',
        unsafe_allow_html=True
    )
    
    if exc and st.session_state.get("show_raw"):
        with st.expander("Technical details (developer mode)"):
            st.code(f"{type(exc).__name__}: {str(exc)}")
    
    if show_retry and st.button("🔄 Retry", key=retry_key, type="secondary"):
        st.rerun()


def safe_link_button(
    label: str,
    url: str | None,
    key: str,
    *,
    use_container_width: bool = True,
    fallback_label: str = "Open manually",
) -> bool:
    """Render link_button with HTML fallback; never raises to UI."""
    if not valid_url(url):
        st.caption("Link unavailable — use alternate options below.")
        return False
    try:
        st.link_button(label, url.strip(), use_container_width=use_container_width, key=key)
        return True
    except TypeError:
        try:
            st.link_button(label, url.strip(), key=key)
            return True
        except Exception as e:
            logger.warning("link_button failed: %s", e)
    except Exception as e:
        logger.warning("link_button failed: %s", e)

    try:
        st.markdown(
            f'<a class="cos-ext-link" href="{url.strip()}" target="_blank" rel="noopener noreferrer">'
            f"{fallback_label} ↗</a>",
            unsafe_allow_html=True,
        )
        return True
    except Exception:
        st.caption("Action temporarily unavailable. Copy URL from developer JSON.")
        return False


def safe_action_row(actions: list[tuple[str, str | None]], key_prefix: str) -> None:
    """Render a row of safe link buttons; skips invalid URLs."""
    try:
        valid_actions = [(lbl, u) for lbl, u in actions if valid_url(u)]
        if not valid_actions:
            st.caption("No external actions available for this item.")
            return
        cols = st.columns(len(valid_actions))
        for col, (label, url) in zip(cols, valid_actions):
            with col:
                safe_link_button(label, url, key=f"{key_prefix}_{label[:12]}", use_container_width=True)
    except Exception as exc:
        logger.exception("Safe action row failed")
        st.caption("Actions temporarily unavailable.")


def with_loading_state(
    loading_message: str = "Processing...",
    timeout: int = 120,
):
    """Decorator to add loading state and timeout handling to functions."""
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        def wrapper(*args, **kwargs):
            loading_placeholder = st.empty()
            loading_placeholder.info(f"{loading_message} ⏳")
            
            try:
                result = func(*args, **kwargs)
                loading_placeholder.empty()
                return result
            except Exception as exc:
                loading_placeholder.empty()
                logger.exception("Function failed: %s", func.__name__)
                user_friendly_error(
                    f"Operation failed",
                    "Please try again or contact support if the issue persists.",
                    exc,
                    show_retry=True,
                    retry_key=f"retry_{func.__name__}"
                )
                return None
        return wrapper
    return decorator


def with_retry(
    max_retries: int = 3,
    base_delay: float = 1.0,
    exponential_backoff: bool = True,
):
    """Decorator to add retry logic with exponential backoff."""
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        def wrapper(*args, **kwargs):
            last_exception = None
            for attempt in range(max_retries):
                try:
                    return func(*args, **kwargs)
                except Exception as exc:
                    last_exception = exc
                    logger.warning(
                        "Attempt %d/%d failed for %s: %s",
                        attempt + 1, max_retries, func.__name__, str(exc)
                    )
                    if attempt < max_retries - 1:
                        delay = base_delay * (2 ** attempt if exponential_backoff else 1)
                        time.sleep(delay)
            
            # All retries exhausted
            logger.exception("All retries exhausted for %s", func.__name__)
            raise last_exception
        return wrapper
    return decorator


def safe_render(component_fn: Callable, fallback_fn: Callable | None = None, component_name: str = "Component") -> Any:
    """Safely render a UI component with fallback."""
    try:
        return component_fn()
    except Exception as exc:
        logger.exception("Component render failed: %s", component_name)
        if fallback_fn:
            try:
                return fallback_fn()
            except Exception as fallback_exc:
                logger.exception("Fallback render failed: %s", component_name)
                user_friendly_error(
                    f"The {component_name} is temporarily unavailable",
                    "Please refresh the page or try again later.",
                    fallback_exc,
                    show_retry=True,
                    retry_key=f"retry_{component_name.replace(' ', '_')}"
                )
        else:
            user_friendly_error(
                f"The {component_name} is temporarily unavailable",
                "Please refresh the page or try again later.",
                exc,
                show_retry=True,
                retry_key=f"retry_{component_name.replace(' ', '_')}"
            )
        return None


def render_loading_spinner(message: str = "Processing...", size: str = "large") -> None:
    """Render a loading spinner with consistent styling."""
    spinner_sizes = {"small": "⏳", "medium": "🔄", "large": "⚙️"}
    icon = spinner_sizes.get(size, "⏳")
    st.markdown(
        f'<div class="cos-loading-state">'
        f'<div class="cos-loading-spinner">{icon}</div>'
        f'<div class="cos-loading-message">{message}</div>'
        f'</div>',
        unsafe_allow_html=True
    )


def render_empty_state_enhanced(
    message: str,
    hint: str = "",
    icon: str = "📭",
    action_label: str = "",
    action_fn: Callable | None = None,
) -> None:
    """Enhanced empty state with optional action button."""
    st.markdown(
        f'<div class="cos-empty-state cos-glass-card">'
        f'<div class="cos-empty-icon">{icon}</div>'
        f'<div class="cos-empty-message">{message}</div>'
        f'<div class="cos-empty-hint">{hint}</div>'
        f'</div>',
        unsafe_allow_html=True
    )
    
    if action_label and action_fn:
        if st.button(action_label, type="secondary"):
            action_fn()


def render_error_boundary(
    render_fn: Callable,
    error_message: str = "This section encountered an error",
    recovery_hint: str = "Try refreshing the page or switching tabs",
) -> None:
    """Error boundary wrapper for UI sections."""
    try:
        render_fn()
    except Exception as exc:
        logger.exception("Error boundary caught exception")
        user_friendly_error(
            error_message,
            recovery_hint,
            exc,
            show_retry=True,
            retry_key=f"retry_boundary_{id(render_fn)}"
        )


def guard_page(render_fn: Callable, page_name: str) -> None:
    """Wrap page render — never expose traceback to end users."""
    try:
        render_fn()
    except Exception as exc:
        logger.exception("Page render failed: %s", page_name)
        user_friendly_error(
            f"The {page_name} module is temporarily unavailable",
            "Retry the action, switch tabs, or run Command Center again.",
            exc,
            show_retry=True,
            retry_key=f"retry_page_{page_name}"
        )


def safe_button(
    label: str,
    key: str,
    *,
    on_click: Callable | None = None,
    args: tuple = (),
    kwargs: dict | None = None,
    type: str = "secondary",
    use_container_width: bool = False,
    disabled: bool = False,
    help: str = "",
) -> bool:
    """Render button with comprehensive error handling and version compatibility."""
    kwargs = kwargs or {}
    try:
        if on_click:
            return st.button(
                label,
                key=key,
                on_click=on_click,
                args=args,
                kwargs=kwargs,
                type=type,
                use_container_width=use_container_width,
                disabled=disabled,
                help=help,
            )
        else:
            return st.button(
                label,
                key=key,
                type=type,
                use_container_width=use_container_width,
                disabled=disabled,
                help=help,
            )
    except TypeError as exc:
        # Fallback for older Streamlit versions without certain parameters
        logger.warning("Button fallback triggered: %s", exc)
        try:
            if on_click:
                return st.button(label, key=key, on_click=on_click, args=args, kwargs=kwargs)
            else:
                return st.button(label, key=key)
        except Exception as fallback_exc:
            logger.exception("Button fallback failed")
            st.caption(f"Button temporarily unavailable: {label}")
            return False
    except Exception as exc:
        logger.exception("Button render failed")
        st.caption(f"Button temporarily unavailable: {label}")
        return False


def safe_primary_button(
    label: str,
    key: str,
    *,
    on_click: Callable | None = None,
    args: tuple = (),
    kwargs: dict | None = None,
    use_container_width: bool = True,
) -> bool:
    """Render primary action button with enhanced error handling."""
    return safe_button(
        label,
        key,
        on_click=on_click,
        args=args,
        kwargs=kwargs,
        type="primary",
        use_container_width=use_container_width,
    )


def render_action_button_group(
    actions: list[dict],
    key_prefix: str = "action_group",
) -> None:
    """Render a group of action buttons with error handling."""
    if not actions:
        st.caption("No actions available.")
        return

    valid_actions = []
    for action in actions:
        if isinstance(action, dict) and action.get("label"):
            valid_actions.append(action)

    if not valid_actions:
        st.caption("No valid actions available.")
        return

    cols = st.columns(len(valid_actions))
    for col, action in zip(cols, valid_actions):
        with col:
            label = action.get("label", "Action")
            url = action.get("url")
            callback = action.get("callback")
            button_type = action.get("type", "secondary")
            
            if url and valid_url(url):
                safe_link_button(
                    label,
                    url,
                    key=f"{key_prefix}_{label[:12]}",
                    use_container_width=True,
                )
            elif callback and callable(callback):
                safe_button(
                    label,
                    key=f"{key_prefix}_{label[:12]}",
                    on_click=callback,
                    type=button_type,
                    use_container_width=True,
                )
            else:
                safe_button(
                    label,
                    key=f"{key_prefix}_{label[:12]}",
                    type=button_type,
                    use_container_width=True,
                    disabled=True,
                    help="Action not available",
                )


def render_icon_button(
    icon: str,
    label: str,
    key: str,
    *,
    on_click: Callable | None = None,
    help: str = "",
) -> bool:
    """Render button with icon prefix."""
    full_label = f"{icon} {label}"
    return safe_button(
        full_label,
        key,
        on_click=on_click,
        help=help,
    )
