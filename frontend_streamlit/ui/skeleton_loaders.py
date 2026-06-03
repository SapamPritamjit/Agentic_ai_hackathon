"""Skeleton loaders for optimistic UI updates."""

from __future__ import annotations

import streamlit as st


def render_skeleton_card(height: str = "120px", width: str = "100%") -> None:
    """Render a skeleton card placeholder."""
    st.markdown(
        f"""
        <div style="
            background: linear-gradient(90deg, #f0f0f0 25%, #e0e0e0 50%, #f0f0f0 75%);
            background-size: 200% 100%;
            animation: shimmer 1.5s infinite;
            border-radius: 8px;
            height: {height};
            width: {width};
            margin-bottom: 12px;
        "></div>
        <style>
        @keyframes shimmer {{
            0% {{ background-position: 200% 0; }}
            100% {{ background-position: -200% 0; }}
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_skeleton_text(lines: int = 3, width: str = "80%") -> None:
    """Render skeleton text lines."""
    for i in range(lines):
        line_width = width if i < lines - 1 else "60%"
        st.markdown(
            f"""
            <div style="
                background: linear-gradient(90deg, #f0f0f0 25%, #e0e0e0 50%, #f0f0f0 75%);
                background-size: 200% 100%;
                animation: shimmer 1.5s infinite;
                border-radius: 4px;
                height: 16px;
                width: {line_width};
                margin-bottom: 8px;
            "></div>
            <style>
            @keyframes shimmer {{
                0% {{ background-position: 200% 0; }}
                100% {{ background-position: -200% 0; }}
            }}
            </style>
            """,
            unsafe_allow_html=True,
        )


def render_skeleton_listing() -> None:
    """Render skeleton for housing listing card."""
    st.markdown(
        """
        <div style="
            border: 1px solid #e5e7eb;
            border-radius: 8px;
            padding: 16px;
            margin-bottom: 12px;
        ">
        <div style="
            background: linear-gradient(90deg, #f0f0f0 25%, #e0e0e0 50%, #f0f0f0 75%);
            background-size: 200% 100%;
            animation: shimmer 1.5s infinite;
            border-radius: 4px;
            height: 20px;
            width: 70%;
            margin-bottom: 12px;
        "></div>
        <div style="
            background: linear-gradient(90deg, #f0f0f0 25%, #e0e0e0 50%, #f0f0f0 75%);
            background-size: 200% 100%;
            animation: shimmer 1.5s infinite;
            border-radius: 4px;
            height: 14px;
            width: 50%;
            margin-bottom: 8px;
        "></div>
        <div style="
            background: linear-gradient(90deg, #f0f0f0 25%, #e0e0e0 50%, #f0f0f0 75%);
            background-size: 200% 100%;
            animation: shimmer 1.5s infinite;
            border-radius: 4px;
            height: 14px;
            width: 40%;
        "></div>
        </div>
        <style>
        @keyframes shimmer {{
            0% {{ background-position: 200% 0; }}
            100% {{ background-position: -200% 0; }}
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_skeleton_insight() -> None:
    """Render skeleton for insight card."""
    st.markdown(
        """
        <div style="
            background: #f9fafb;
            border-radius: 8px;
            padding: 12px;
            margin-bottom: 8px;
            border-left: 3px solid #e5e7eb;
        ">
        <div style="
            background: linear-gradient(90deg, #f0f0f0 25%, #e0e0e0 50%, #f0f0f0 75%);
            background-size: 200% 100%;
            animation: shimmer 1.5s infinite;
            border-radius: 4px;
            height: 16px;
            width: 60%;
            margin-bottom: 8px;
        "></div>
        <div style="
            background: linear-gradient(90deg, #f0f0f0 25%, #e0e0e0 50%, #f0f0f0 75%);
            background-size: 200% 100%;
            animation: shimmer 1.5s infinite;
            border-radius: 4px;
            height: 12px;
            width: 90%;
            margin-bottom: 4px;
        "></div>
        <div style="
            background: linear-gradient(90deg, #f0f0f0 25%, #e0e0e0 50%, #f0f0f0 75%);
            background-size: 200% 100%;
            animation: shimmer 1.5s infinite;
            border-radius: 4px;
            height: 12px;
            width: 75%;
        "></div>
        </div>
        <style>
        @keyframes shimmer {{
            0% {{ background-position: 200% 0; }}
            100% {{ background-position: -200% 0; }}
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_skeleton_action() -> None:
    """Render skeleton for action item."""
    st.markdown(
        """
        <div style="
            display: flex;
            align-items: center;
            gap: 8px;
            padding: 8px 0;
            border-bottom: 1px solid #f3f4f6;
        ">
        <div style="
            background: linear-gradient(90deg, #f0f0f0 25%, #e0e0e0 50%, #f0f0f0 75%);
            background-size: 200% 100%;
            animation: shimmer 1.5s infinite;
            border-radius: 50%;
            height: 16px;
            width: 16px;
        "></div>
        <div style="
            background: linear-gradient(90deg, #f0f0f0 25%, #e0e0e0 50%, #f0f0f0 75%);
            background-size: 200% 100%;
            animation: shimmer 1.5s infinite;
            border-radius: 4px;
            height: 14px;
            width: 70%;
        "></div>
        </div>
        <style>
        @keyframes shimmer {{
            0% {{ background-position: 200% 0; }}
            100% {{ background-position: -200% 0; }}
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_skeleton_grid(columns: int = 3, rows: int = 2) -> None:
    """Render a grid of skeleton cards."""
    cols = st.columns(columns)
    for _ in range(rows):
        for col in cols:
            with col:
                render_skeleton_card(height="100px")


def render_loading_spinner(message: str = "Processing...") -> None:
    """Render a custom loading spinner with message."""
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


def render_progress_bar(progress: int, message: str = "") -> None:
    """Render a progress bar with optional message."""
    color = "#3b82f6" if progress < 100 else "#10b981"
    st.markdown(
        f"""
        <div style="margin: 12px 0;">
        {f'<div style="color: #6b7280; font-size: 0.85rem; margin-bottom: 6px;">{message}</div>' if message else ''}
        <div style="
            background: #e5e7eb;
            border-radius: 9999px;
            height: 8px;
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
        """,
        unsafe_allow_html=True,
    )
