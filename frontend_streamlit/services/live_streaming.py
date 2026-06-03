"""Live streaming and incremental rendering for real-time updates."""

from __future__ import annotations

import asyncio
import json
import time
from typing import Any, Callable, Generator

import streamlit as st


class IncrementalRenderer:
    """Manager for incremental rendering of streaming content."""
    
    def __init__(self):
        self._chunks: list[str] = []
        self._current_position = 0
        self._is_complete = False
    
    def add_chunk(self, chunk: str) -> None:
        """Add a chunk of content to render."""
        self._chunks.append(chunk)
    
    def get_next_chunk(self) -> str | None:
        """Get the next chunk to render."""
        if self._current_position < len(self._chunks):
            chunk = self._chunks[self._current_position]
            self._current_position += 1
            return chunk
        return None
    
    def get_all_chunks(self) -> list[str]:
        """Get all chunks."""
        return self._chunks
    
    def is_complete(self) -> bool:
        """Check if rendering is complete."""
        return self._is_complete
    
    def mark_complete(self) -> None:
        """Mark rendering as complete."""
        self._is_complete = True
    
    def reset(self) -> None:
        """Reset the renderer for new content."""
        self._chunks = []
        self._current_position = 0
        self._is_complete = False


class LiveUpdateManager:
    """Manager for live updates with polling-based simulation."""
    
    def __init__(self, poll_interval: float = 0.5):
        self.poll_interval = poll_interval
        self._update_handlers: dict[str, Callable] = {}
        self._last_update_time: dict[str, float] = {}
    
    def register_handler(self, key: str, handler: Callable) -> None:
        """Register a handler for live updates."""
        self._update_handlers[key] = handler
        self._last_update_time[key] = time.time()
    
    def trigger_update(self, key: str) -> None:
        """Trigger an update for a specific key."""
        if key in self._update_handlers:
            self._last_update_time[key] = time.time()
    
    def should_update(self, key: str) -> bool:
        """Check if an update should be triggered."""
        if key not in self._last_update_time:
            return True
        return time.time() - self._last_update_time[key] > self.poll_interval
    
    def get_handler(self, key: str) -> Callable | None:
        """Get the handler for a specific key."""
        return self._update_handlers.get(key)


class StreamingResponse:
    """Simulated streaming response for incremental rendering."""
    
    def __init__(self, content: str, chunk_size: int = 50):
        self.content = content
        self.chunk_size = chunk_size
        self._position = 0
    
    def stream_chunks(self) -> Generator[str, None, None]:
        """Stream content in chunks."""
        while self._position < len(self.content):
            chunk = self.content[self._position:self._position + self.chunk_size]
            self._position += self.chunk_size
            yield chunk
            time.sleep(0.05)  # Simulate network delay
    
    def is_complete(self) -> bool:
        """Check if streaming is complete."""
        return self._position >= len(self.content)


def render_incremental_text(
    placeholder,
    text: str,
    chunk_size: int = 50,
    delay: float = 0.05,
) -> None:
    """Render text incrementally with streaming effect."""
    renderer = IncrementalRenderer()
    
    # Split text into chunks
    for i in range(0, len(text), chunk_size):
        renderer.add_chunk(text[i:i + chunk_size])
    
    renderer.mark_complete()
    
    # Render chunks
    displayed_text = ""
    for chunk in renderer.get_all_chunks():
        displayed_text += chunk
        placeholder.markdown(displayed_text)
        time.sleep(delay)


def render_live_status(
    placeholder,
    status: str,
    message: str = "",
    progress: int = 0,
) -> None:
    """Render a live status indicator with progress."""
    status_colors = {
        "pending": "#6b7280",
        "running": "#3b82f6",
        "success": "#10b981",
        "error": "#ef4444",
        "warning": "#f59e0b",
    }
    
    color = status_colors.get(status, "#6b7280")
    
    status_html = f"""
    <div style="
        display: flex;
        align-items: center;
        gap: 8px;
        padding: 8px 12px;
        background: #f9fafb;
        border-radius: 6px;
        border-left: 3px solid {color};
    ">
    <div style="
        width: 8px;
        height: 8px;
        border-radius: 50%;
        background: {color};
        animation: pulse 1.5s infinite;
    "></div>
    <span style="color: #374151; font-size: 0.85rem; font-weight: 500;">{status.upper()}</span>
    {f'<span style="color: #6b7280; font-size: 0.8rem;">· {message}</span>' if message else ''}
    </div>
    <style>
    @keyframes pulse {{
        0%, 100% {{ opacity: 1; }}
        50% {{ opacity: 0.5; }}
    }}
    </style>
    """
    
    if progress > 0:
        status_html += f"""
        <div style="margin-top: 8px;">
        <div style="
            background: #e5e7eb;
            border-radius: 9999px;
            height: 6px;
            overflow: hidden;
        ">
        <div style="
            background: {color};
            height: 100%;
            width: {progress}%;
            transition: width 0.3s ease;
        "></div>
        </div>
        <div style="color: #6b7280; font-size: 0.75rem; text-align: right; margin-top: 4px;">{progress}%</div>
        </div>
        """
    
    placeholder.markdown(status_html, unsafe_allow_html=True)


def render_agent_progress(
    placeholder,
    agents: list[str],
    completed: list[str],
    current: str | None = None,
) -> None:
    """Render agent execution progress."""
    progress_html = '<div style="display: flex; flex-direction: column; gap: 6px;">'
    
    for agent in agents:
        is_completed = agent in completed
        is_current = agent == current
        
        status_icon = "✓" if is_completed else ("⟳" if is_current else "○")
        status_color = "#10b981" if is_completed else ("#3b82f6" if is_current else "#d1d5db")
        
        progress_html += f"""
        <div style="
            display: flex;
            align-items: center;
            gap: 8px;
            padding: 6px 10px;
            background: {'#ecfdf5' if is_completed else ('#eff6ff' if is_current else '#f9fafb')};
            border-radius: 4px;
            border-left: 2px solid {status_color};
        ">
        <span style="color: {status_color}; font-weight: bold;">{status_icon}</span>
        <span style="color: {'#065f46' if is_completed else ('#1e40af' if is_current else '#6b7280')}; font-size: 0.85rem;">{agent}</span>
        {f'<span style="color: #6b7280; font-size: 0.75rem; margin-left: auto;">running...</span>' if is_current else ''}
        </div>
        """
    
    progress_html += "</div>"
    placeholder.markdown(progress_html, unsafe_allow_html=True)


def render_streaming_insight(
    placeholder,
    insight: dict,
    chunk_size: int = 30,
) -> None:
    """Render an insight with streaming text effect."""
    title = insight.get("title", "")
    message = insight.get("message", "")
    
    # Render title immediately
    placeholder.markdown(f"**{title}**")
    
    # Stream message
    message_placeholder = st.empty()
    render_incremental_text(message_placeholder, message, chunk_size)


# Global instances
_incremental_renderer: IncrementalRenderer | None = None
_live_update_manager: LiveUpdateManager | None = None


def get_incremental_renderer() -> IncrementalRenderer:
    """Get the global incremental renderer instance."""
    global _incremental_renderer
    if _incremental_renderer is None:
        _incremental_renderer = IncrementalRenderer()
    return _incremental_renderer


def get_live_update_manager() -> LiveUpdateManager:
    """Get the global live update manager instance."""
    global _live_update_manager
    if _live_update_manager is None:
        _live_update_manager = LiveUpdateManager()
    return _live_update_manager
