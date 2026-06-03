"""Collect raw tasks from all CampusOS agents before deduplication."""

from __future__ import annotations

import uuid
from typing import Any

from utils.dates import due_in_days, priority_for_category


def _task(
    text: str,
    category: str,
    icon: str = "→",
    priority: str | None = None,
    due_days: int | None = None,
    agent: str | None = None,
    quick_action: dict | None = None,
    depends_on: list[str] | None = None,
) -> dict[str, Any]:
    p = priority or priority_for_category(category, 0)
    return {
        "id": str(uuid.uuid4())[:12],
        "text": text.strip(),
        "category": category,
        "agent": agent or category,
        "icon": icon,
        "priority": p,
        "due_date": due_in_days(due_days or (2 if p == "high" else 7)),
        "due_days": due_days,
        "completed": False,
        "quick_action": quick_action,
        "depends_on": depends_on or [],
    }


def collect_raw_tasks(formatted: dict, task_result: dict | None = None) -> list[dict[str, Any]]:
    """Gather all agent-suggested tasks without deduplication."""
    tasks: list[dict] = []

    for step in (task_result or {}).get("suggested_next_actions") or []:
        if step and isinstance(step, str):
            tasks.append(_task(step, "system", "⚡", "medium", 3, "system"))

    for job in (formatted.get("internships") or [])[:4]:
        tasks.append(_task(
            f"Apply to {job.get('title', 'role')} at {job.get('company', 'company')}",
            "career", "💼", "high", 5,
            quick_action={"type": "link", "url": job.get("apply_link"), "label": "Open apply link"},
        ))

    for s in (formatted.get("scholarships") or [])[:3]:
        tasks.append(_task(
            f"Submit documents for {s.get('name', 'scholarship')}",
            "government", "🏛", "high", 14,
            quick_action={"type": "link", "url": s.get("apply_url"), "label": "NSP portal"},
        ))

    h = formatted.get("housing") or {}
    if h.get("listings"):
        tasks.append(_task("Schedule PG/hostel visit near campus", "housing", "🏠", "medium", 4))
        tasks.append(_task("Verify hostel route and walking time to university", "housing", "🏠", "medium", 3))

    if (formatted.get("academic") or {}).get("weeks"):
        tasks.append(_task("Add Week 1 study blocks to your calendar", "academic", "📚", "medium", 2))
        tasks.append(_task("Sync study plan with exam dates", "academic", "📚", "medium", 5))

    if (formatted.get("travel") or {}).get("itinerary"):
        tasks.append(_task("Book transport and confirm hostel for trip", "travel", "✈️", "medium", 10))
        tasks.append(_task("Check return tickets for weekend trip", "travel", "✈️", "low", 12))

    budget = formatted.get("budget") or {}
    if budget.get("rent"):
        tasks.append(_task("Set budget alert if rent exceeds 50% of monthly plan", "finance", "💰", "high", 1))
        tasks.append(_task("Review rent vs food allocation this month", "finance", "💰", "medium", 2))

    for tip in ((formatted.get("finance") or {}).get("savings_tips") or [])[:2]:
        tasks.append(_task(tip, "finance", "💡", "low", 14))

    if not tasks:
        tasks.append(_task(
            "Run CampusOS with your university, budget, and goals",
            "system", "🎓", "medium", 1,
        ))

    return tasks
