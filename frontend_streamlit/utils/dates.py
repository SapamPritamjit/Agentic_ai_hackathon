"""Date helpers for actions and reminders."""

from __future__ import annotations

from datetime import date, timedelta


def due_in_days(days: int) -> str:
    return (date.today() + timedelta(days=days)).isoformat()


def priority_for_category(category: str, index: int = 0) -> str:
    if category in ("government", "career") and index == 0:
        return "high"
    if category in ("finance", "housing"):
        return "medium"
    return "low"
