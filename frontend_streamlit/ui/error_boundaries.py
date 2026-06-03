"""Error boundaries and safe render containers for resilient UI."""

from __future__ import annotations

import traceback
from typing import Any, Callable

import streamlit as st


class ErrorBoundary:
    """Error boundary component for isolating render failures."""
    
    def __init__(self, section_name: str):
        self.section_name = section_name
        self.error = None
        self.error_count = 0
    
    def render(self, render_fn: Callable, fallback_fn: Callable | None = None) -> None:
        """Render content with error isolation."""
        try:
            render_fn()
        except Exception as e:
            self.error = e
            self.error_count += 1
            
            # Log error
            error_msg = f"Error in {self.section_name}: {str(e)}"
            st.error(error_msg)
            
            # Show fallback if available
            if fallback_fn:
                try:
                    fallback_fn()
                except Exception:
                    self._render_default_fallback()
            else:
                self._render_default_fallback()
    
    def _render_default_fallback(self) -> None:
        """Render default fallback card."""
        st.markdown(
            f"""
            <div style="
                background: #fef3c7;
                border: 1px solid #f59e0b;
                border-radius: 8px;
                padding: 16px;
                margin: 12px 0;
            ">
            <div style="display: flex; align-items: center; gap: 8px; margin-bottom: 8px;">
            <span style="font-size: 1.2rem;">⚠️</span>
            <strong style="color: #92400e;">{self.section_name} Unavailable</strong>
            </div>
            <p style="color: #92400e; font-size: 0.9rem; margin: 0;">
            This section encountered an error. Other sections continue to work normally.
            </p>
            <div style="margin-top: 8px; font-size: 0.8rem; color: #b45309;">
            Error count: {self.error_count}
            </div>
            </div>
            """,
            unsafe_allow_html=True,
        )


def safe_render_container(
    section_name: str,
    render_fn: Callable,
    fallback_fn: Callable | None = None,
    show_retry: bool = True,
) -> None:
    """Render a section with error isolation and optional retry."""
    container = st.container()
    
    with container:
        try:
            render_fn()
        except Exception as e:
            # Log the error
            st.error(f"Error in {section_name}: {str(e)}")
            
            # Show error details in expander
            with st.expander("View error details", expanded=False):
                st.code(traceback.format_exc())
            
            # Show fallback if available
            if fallback_fn:
                try:
                    fallback_fn()
                except Exception:
                    _render_fallback_card(section_name, show_retry)
            else:
                _render_fallback_card(section_name, show_retry)


def _render_fallback_card(section_name: str, show_retry: bool = True) -> None:
    """Render a fallback card for failed sections."""
    st.markdown(
        f"""
        <div style="
            background: #f9fafb;
            border: 1px solid #e5e7eb;
            border-radius: 8px;
            padding: 16px;
            margin: 12px 0;
        ">
        <div style="display: flex; align-items: center; gap: 8px; margin-bottom: 8px;">
        <span style="font-size: 1.2rem;">⚠️</span>
        <strong style="color: #374151;">{section_name} Temporarily Unavailable</strong>
        </div>
        <p style="color: #6b7280; font-size: 0.9rem; margin: 0;">
        This section encountered an error. Other sections continue to work normally.
        </p>
        </div>
        """,
        unsafe_allow_html=True,
    )
    
    if show_retry:
        if st.button("Retry", key=f"retry_{section_name}"):
            st.rerun()


def render_section_with_boundary(
    section_name: str,
    render_fn: Callable,
    fallback_content: str | None = None,
) -> None:
    """Render a section with error boundary."""
    boundary = ErrorBoundary(section_name)
    
    def fallback():
        if fallback_content:
            st.info(fallback_content)
        else:
            st.info(f"{section_name} is temporarily unavailable. Please try again later.")
    
    boundary.render(render_fn, fallback)


def isolated_container(key: str):
    """Create an isolated container that won't affect other sections on error."""
    return st.container(key=key)


def safe_metric(label: str, value: Any, help_text: str = "") -> None:
    """Render a metric with error handling."""
    try:
        st.metric(label, value, help=help_text)
    except Exception:
        st.markdown(
            f"""
            <div style="
                background: #f3f4f6;
                border-radius: 4px;
                padding: 8px 12px;
                margin: 4px 0;
            ">
            <div style="color: #6b7280; font-size: 0.85rem;">{label}</div>
            <div style="color: #9ca3af; font-size: 0.9rem;">—</div>
            </div>
            """,
            unsafe_allow_html=True,
        )


def safe_chart(chart_fn: Callable) -> None:
    """Render a chart with error handling."""
    try:
        chart_fn()
    except Exception as e:
        st.warning(f"Chart unavailable: {str(e)}")


def safe_dataframe(df, **kwargs) -> None:
    """Render a dataframe with error handling."""
    try:
        st.dataframe(df, **kwargs)
    except Exception:
        st.info("Data unavailable")


def safe_plot(plot_fn: Callable) -> None:
    """Render a plot with error handling."""
    try:
        plot_fn()
    except Exception as e:
        st.warning(f"Plot unavailable: {str(e)}")


def safe_expander(label: str, render_fn: Callable, expanded: bool = False) -> None:
    """Render an expander with error handling."""
    try:
        with st.expander(label, expanded=expanded):
            render_fn()
    except Exception:
        st.caption(f"{label} content unavailable")


def safe_columns(render_fn: Callable, num_columns: int = 2) -> None:
    """Render columns with error handling."""
    try:
        cols = st.columns(num_columns)
        render_fn(cols)
    except Exception:
        st.warning("Layout unavailable")


def render_loading_state(message: str = "Loading...") -> None:
    """Render a loading state placeholder."""
    st.markdown(
        f"""
        <div style="
            display: flex;
            align-items: center;
            justify-content: center;
            gap: 12px;
            padding: 24px;
            background: #f9fafb;
            border-radius: 8px;
            margin: 16px 0;
        ">
        <div style="
            border: 3px solid #e5e7eb;
            border-top: 3px solid #3b82f6;
            border-radius: 50%;
            width: 24px;
            height: 24px;
            animation: spin 1s linear infinite;
        "></div>
        <span style="color: #6b7280; font-size: 0.9rem;">{message}</span>
        </div>
        <style>
        @keyframes spin {{
            0% {{ transform: rotate(0deg); }}
            100% {{ transform: rotate(360deg); }}
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_empty_state(message: str, icon: str = "📭") -> None:
    """Render an empty state placeholder."""
    st.markdown(
        f"""
        <div style="
            text-align: center;
            padding: 32px;
            background: #f9fafb;
            border-radius: 8px;
            margin: 16px 0;
        ">
        <div style="font-size: 2rem; margin-bottom: 8px;">{icon}</div>
        <div style="color: #6b7280; font-size: 0.9rem;">{message}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
