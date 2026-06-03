"""AI Life Execution Engine — deduplicated, grouped, prioritized tasks with execution timeline."""

from __future__ import annotations

import streamlit as st

from services.actions import build_execution_timeline, detect_execution_conflicts, get_execution_summary
from ui.primitives import render_chip, render_section_header
from ui.error_boundaries import safe_render_container, safe_expander, safe_metric

_PRIORITY_CLASS = {
    "high": "cos-priority-urgent",
    "medium": "cos-priority-medium",
    "low": "cos-priority-info",
}
_PAGE_SIZE = 8


def _toggle(store, action_id: str) -> None:
    completed = st.session_state.get(f"chk_{action_id}", False)
    store.set_action_completed(action_id, completed)


def render_action_center(actions: list[dict], user_id: str, store, compact: bool = False) -> None:
    if not actions:
        return

    pending = [a for a in actions if not a.get("completed")]
    done = [a for a in actions if a.get("completed")]

    # Execution summary
    summary = get_execution_summary(actions)
    render_section_header(
        "AI Life Execution Engine",
        f"{len(pending)} active · {len(done)} completed · {summary.get('completion_rate', 0):.0%} complete",
        "⚡",
    )

    # Execution metrics row with error boundary
    if not compact:
        safe_render_container(
            "execution_metrics",
            lambda: _render_execution_metrics(summary, actions),
            fallback_fn=lambda: st.info("Metrics temporarily unavailable")
        )

    # Conflict detection with error boundary
    conflicts = detect_execution_conflicts(pending)
    if conflicts and not compact:
        safe_expander(
            "⚠️ Execution Conflicts Detected",
            lambda: [st.caption(f"• {conflict.get('message', 'Conflict detected')}") for conflict in conflicts],
            expanded=False
        )

    # View toggle
    view_mode = st.radio(
        "View mode",
        ["Task List", "Execution Timeline"],
        horizontal=True,
        label_visibility="collapsed",
        key="action_view_mode"
    )

    if view_mode == "Execution Timeline" and not compact:
        safe_render_container(
            "execution_timeline",
            lambda: _render_execution_timeline(actions),
            fallback_fn=lambda: st.info("Timeline temporarily unavailable")
        )
    else:
        safe_render_container(
            "task_list",
            lambda: _render_task_list(pending, done, store, compact),
            fallback_fn=lambda: st.info("Task list temporarily unavailable")
        )


def _render_execution_metrics(summary: dict, actions: list[dict]) -> None:
    """Render execution metrics row."""
    c1, c2, c3, c4 = st.columns(4)
    
    with c1:
        safe_metric(
            "Total Tasks",
            summary.get("total_tasks", 0),
            help_text="Total tasks across all agents"
        )
    
    with c2:
        safe_metric(
            "Pending",
            summary.get("pending", 0),
            help_text="Tasks awaiting completion"
        )
    
    with c3:
        completion_rate = summary.get("completion_rate", 0) * 100
        safe_metric(
            "Complete",
            f"{completion_rate:.0f}%",
            help_text=f"{summary.get('completed', 0)} of {summary.get('total_tasks', 0)} tasks"
        )
    
    with c4:
        has_deps = summary.get("has_dependencies", 0)
        safe_metric(
            "Dependencies",
            has_deps,
            help_text="Tasks with dependencies"
        )


def _render_execution_timeline(actions: list[dict]) -> None:
    """Render unified execution timeline."""
    timeline = build_execution_timeline(actions)
    
    if not timeline:
        st.caption("No tasks to schedule.")
        return
    
    st.markdown("### 📅 Execution Timeline")
    st.caption("Tasks scheduled based on priority, dependencies, and execution score")
    
    # Group by date
    by_date = {}
    for item in timeline:
        date = item.get("date", "")
        by_date.setdefault(date, []).append(item)
    
    for date, items in sorted(by_date.items()):
        with st.container(border=True):
            st.markdown(f"**{items[0].get('day_label', date)}**")
            
            for item in items:
                score = item.get("execution_score", 0)
                priority = item.get("priority", "medium")
                deps = item.get("dependencies", [])
                
                col1, col2, col3 = st.columns([0.1, 0.7, 0.2])
                with col1:
                    st.markdown(f'<div style="font-size:1.2rem">{item.get("icon", "→")}</div>', unsafe_allow_html=True)
                with col2:
                    st.markdown(f"**{item.get('title', '')}**")
                    st.caption(f"{item.get('body', '')}")
                    if deps:
                        st.caption(f"🔗 Depends on: {', '.join(deps)}")
                with col3:
                    st.markdown(
                        f'<div style="font-size:0.7rem;color:#94a3b8;">Score: {score:.0f}</div>',
                        unsafe_allow_html=True
                    )
                    st.markdown(
                        f'<span class="priority-{priority}">{priority.upper()}</span>',
                        unsafe_allow_html=True
                    )


def _render_task_list(pending: list[dict], done: list[dict], store, compact: bool) -> None:
    """Render traditional task list view."""
    by_priority: dict[str, list] = {"high": [], "medium": [], "low": []}
    for a in pending:
        by_priority.setdefault(a.get("priority", "medium"), []).append(a)

    page = st.session_state.setdefault("action_page", 0)
    urgent = by_priority.get("high", []) + by_priority.get("medium", [])[:3]
    display = urgent if compact else pending
    total_pages = max(1, (len(display) + _PAGE_SIZE - 1) // _PAGE_SIZE)
    page = min(page, total_pages - 1)
    st.session_state.action_page = page

    if not compact and total_pages > 1:
        c1, c2, c3 = st.columns([1, 2, 1])
        with c1:
            if st.button("← Prev", disabled=page <= 0, key=f"act_prev_{page}"):
                st.session_state.action_page = max(0, page - 1)
                st.rerun()
        with c2:
            st.caption(f"Page {page + 1} / {total_pages}")
        with c3:
            if st.button("Next →", disabled=page >= total_pages - 1, key=f"act_next_{page}"):
                st.session_state.action_page = min(total_pages - 1, page + 1)
                st.rerun()

    slice_start = page * _PAGE_SIZE if not compact else 0
    slice_end = slice_start + (5 if compact else _PAGE_SIZE)
    page_items = display[slice_start:slice_end]

    # Track global index for unique keys
    global_idx = 0
    for priority in ("high", "medium", "low"):
        group = [a for a in page_items if a.get("priority") == priority]
        if not group:
            continue
        label = {"high": "🔴 Urgent", "medium": "🟠 This week", "low": "🔵 When you can"}[priority]
        expanded = priority == "high" or (priority == "medium" and not compact)
        with st.expander(label, expanded=expanded, key=f"expander_{priority}_{page}"):
            for item in group:
                _render_task_row(item, store, idx=global_idx, page=page)
                global_idx += 1

    if done and not compact:
        with st.expander(f"🟢 Completed ({len(done)})", expanded=False, key=f"expander_done_{page}"):
            for idx, item in enumerate(done[:6]):
                _render_task_row(item, store, completed=True, idx=idx + global_idx, page=page)


def _render_task_row(item: dict, store, completed: bool = False, idx: int = 0, page: int = 0) -> None:
    aid = item.get("id") or item.get("text", "")[:8]
    priority = item.get("priority", "medium")
    pclass = _PRIORITY_CLASS.get(priority, "cos-priority-info")
    due = item.get("due_date", "—")
    deps = item.get("depends_on") or []
    score = item.get("execution_score", 0)

    with st.container(border=True):
        st.markdown(f'<div class="cos-glass-card {pclass}">', unsafe_allow_html=True)
        col1, col2 = st.columns([0.06, 0.94])
        with col1:
            st.checkbox(
                "done",
                value=completed or bool(item.get("completed")),
                key=f"chk_{aid}_{idx}_{page}_{priority}",
                label_visibility="collapsed",
                on_change=_toggle,
                args=(store, aid),
            )
        with col2:
            style = "text-decoration:line-through;opacity:0.55" if completed else ""
            dep_txt = f" · 🔗 depends on: {', '.join(deps)}" if deps else ""
            score_txt = f" · Score: {score:.0f}" if score > 0 else ""
            st.markdown(
                f"<div style='{style}' class='cos-wrap-text'>"
                f"{item.get('icon', '→')} <b>{item.get('text', '')}</b><br/>"
                f"<span class='priority-{priority}'>[{priority.upper()}]</span> · Due {due}"
                f"{dep_txt}{score_txt}</div>",
                unsafe_allow_html=True,
            )
            merged = item.get("merged_from")
            if merged and len(merged) > 1 and not completed:
                with st.expander("Merged from similar tasks", expanded=False, key=f"merged_{aid}_{idx}_{page}"):
                    for m in merged:
                        st.caption(f"· {m[:100]}")
            qa = item.get("quick_action")
            if qa and qa.get("url") and str(qa["url"]).startswith("http"):
                st.link_button(qa.get("label", "Quick action"), qa["url"], use_container_width=True, key=f"qa_{aid}_{idx}_{page}")
        st.markdown("</div>", unsafe_allow_html=True)
