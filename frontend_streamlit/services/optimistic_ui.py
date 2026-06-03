"""Optimistic UI updates for immediate feedback."""

from __future__ import annotations

import time
from typing import Any, Callable

import streamlit as st


class OptimisticUI:
    """Manager for optimistic UI updates with rollback on failure."""
    
    def __init__(self):
        self._pending_updates: dict[str, Any] = {}
        self._rollback_handlers: dict[str, Callable] = {}
    
    def update_state(self, key: str, value: Any, rollback_handler: Callable | None = None) -> None:
        """Update session state immediately with optional rollback handler."""
        # Store old value for rollback
        old_value = st.session_state.get(key)
        
        # Update state
        st.session_state[key] = value
        
        # Store rollback info
        self._pending_updates[key] = {
            "old_value": old_value,
            "new_value": value,
            "timestamp": time.time(),
        }
        
        if rollback_handler:
            self._rollback_handlers[key] = rollback_handler
    
    def commit(self, key: str) -> None:
        """Commit an optimistic update (remove from pending)."""
        if key in self._pending_updates:
            del self._pending_updates[key]
        if key in self._rollback_handlers:
            del self._rollback_handlers[key]
    
    def rollback(self, key: str) -> None:
        """Rollback an optimistic update to previous state."""
        if key in self._pending_updates:
            old_value = self._pending_updates[key]["old_value"]
            st.session_state[key] = old_value
            del self._pending_updates[key]
        
        if key in self._rollback_handlers:
            handler = self._rollback_handlers[key]
            del self._rollback_handlers[key]
            try:
                handler()
            except Exception:
                pass
    
    def rollback_all(self) -> None:
        """Rollback all pending optimistic updates."""
        keys = list(self._pending_updates.keys())
        for key in keys:
            self.rollback(key)
    
    def get_pending_keys(self) -> list[str]:
        """Get list of keys with pending updates."""
        return list(self._pending_updates.keys())
    
    def is_pending(self, key: str) -> bool:
        """Check if a key has a pending update."""
        return key in self._pending_updates


def with_optimistic_update(
    key: str,
    value: Any,
    rollback_handler: Callable | None = None,
) -> Callable:
    """Decorator to wrap async functions with optimistic UI updates."""
    def decorator(func: Callable) -> Callable:
        async def wrapper(*args: Any, **kwargs: Any) -> Any:
            ui = get_optimistic_ui()
            try:
                # Apply optimistic update
                ui.update_state(key, value, rollback_handler)
                
                # Execute function
                result = await func(*args, **kwargs)
                
                # Commit on success
                ui.commit(key)
                return result
            except Exception as e:
                # Rollback on failure
                ui.rollback(key)
                raise e
        return wrapper
    return decorator


# Global instance
_optimistic_ui: OptimisticUI | None = None


def get_optimistic_ui() -> OptimisticUI:
    """Get the global optimistic UI instance."""
    global _optimistic_ui
    if _optimistic_ui is None:
        _optimistic_ui = OptimisticUI()
    return _optimistic_ui


def show_success_message(message: str, duration: int = 3) -> None:
    """Show a temporary success message."""
    if "_success_messages" not in st.session_state:
        st.session_state["_success_messages"] = []
    
    st.session_state["_success_messages"].append({
        "message": message,
        "timestamp": time.time(),
        "duration": duration,
    })


def show_error_message(message: str, duration: int = 5) -> None:
    """Show a temporary error message."""
    if "_error_messages" not in st.session_state:
        st.session_state["_error_messages"] = []
    
    st.session_state["_error_messages"].append({
        "message": message,
        "timestamp": time.time(),
        "duration": duration,
    })


def render_temporary_messages() -> None:
    """Render temporary success/error messages and clean up expired ones."""
    current_time = time.time()
    
    # Success messages
    if "_success_messages" in st.session_state:
        active_messages = []
        for msg in st.session_state["_success_messages"]:
            if current_time - msg["timestamp"] < msg["duration"]:
                st.success(msg["message"])
                active_messages.append(msg)
        st.session_state["_success_messages"] = active_messages
    
    # Error messages
    if "_error_messages" in st.session_state:
        active_messages = []
        for msg in st.session_state["_error_messages"]:
            if current_time - msg["timestamp"] < msg["duration"]:
                st.error(msg["message"])
                active_messages.append(msg)
        st.session_state["_error_messages"] = active_messages


def update_with_animation(
    key: str,
    value: Any,
    animation_type: str = "fade",
) -> None:
    """Update state with animation effect."""
    st.session_state[key] = value
    st.session_state[f"{key}_animation"] = {
        "type": animation_type,
        "timestamp": time.time(),
    }


def render_animation(key: str) -> str:
    """Get CSS class for animation if active."""
    animation_key = f"{key}_animation"
    if animation_key in st.session_state:
        animation = st.session_state[animation_key]
        if time.time() - animation["timestamp"] < 0.5:  # Animation active for 500ms
            return f"animate-{animation['type']}"
    return ""
