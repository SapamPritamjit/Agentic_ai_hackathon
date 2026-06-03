"""Aggregate cross-agent events into a unified 7-day AI timeline."""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any

from utils.dates import due_in_days


def _parse_due(due: str) -> datetime | None:
    try:
        return datetime.strptime(due, "%Y-%m-%d")
    except (ValueError, TypeError):
        return None


def build_seven_day_timeline(formatted: dict, actions: list[dict] | None = None) -> list[dict[str, Any]]:
    """Return [{day, date, title, body, priority, agent, icon}] sorted by date."""
    events: list[dict] = []
    today = datetime.now().date()

    for s in (formatted.get("scholarships") or []):
        deadline = s.get("deadline", "")
        if deadline and str(deadline).lower() not in ("rolling", "n/a", ""):
            events.append({
                "title": f"Scholarship deadline: {s.get('name', 'Scheme')}",
                "body": f"Submit via NSP before {deadline}",
                "priority": s.get("deadline_urgency", "high"),
                "agent": "government",
                "icon": "🏛",
                "offset_days": 5,
            })

    ac = formatted.get("academic") or {}
    if ac.get("weeks"):
        events.append({
            "title": "Study Week 1 checkpoint",
            "body": ac.get("title", "Complete topics in Academic tab"),
            "priority": "medium",
            "agent": "academic",
            "icon": "📚",
            "offset_days": 2,
        })

    for job in (formatted.get("internships") or [])[:2]:
        dl = job.get("deadline", "")
        if dl and str(dl).lower() not in ("rolling", ""):
            events.append({
                "title": f"Apply: {job.get('title', 'Internship')}",
                "body": job.get("company", ""),
                "priority": "high",
                "agent": "career",
                "icon": "💼",
                "offset_days": 4,
            })

    h = formatted.get("housing") or {}
    if h.get("listings"):
        events.append({
            "title": "Housing visit window",
            "body": "Shortlist PG/hostel and verify commute on map",
            "priority": "medium",
            "agent": "housing",
            "icon": "🏠",
            "offset_days": 3,
        })

    tr = formatted.get("travel") or {}
    if tr.get("itinerary"):
        events.append({
            "title": f"Trip: {tr.get('destination', 'Getaway')}",
            "body": f"{tr.get('days', '?')} days · ₹{tr.get('budget_inr', '—')}",
            "priority": "low",
            "agent": "travel",
            "icon": "✈️",
            "offset_days": 6,
        })

    if formatted.get("budget", {}).get("rent"):
        events.append({
            "title": "Budget rent review",
            "body": "Ensure rent stays under 50% of monthly plan",
            "priority": "high",
            "agent": "finance",
            "icon": "💰",
            "offset_days": 1,
        })

    for a in (actions or [])[:5]:
        due = a.get("due_date")
        dt = _parse_due(due) if due else None
        offset = (dt.date() - today).days if dt else 3
        if 0 <= offset <= 7:
            events.append({
                "title": a.get("text", "Task")[:80],
                "body": f"From {a.get('agent', 'CampusOS')} Action Center",
                "priority": a.get("priority", "medium"),
                "agent": a.get("agent", "system"),
                "icon": a.get("icon", "→"),
                "offset_days": offset,
            })

    # Assign dates and dedupe by title
    seen: set[str] = set()
    timeline: list[dict] = []
    for ev in events:
        key = ev["title"].lower()
        if key in seen:
            continue
        seen.add(key)
        day = today + timedelta(days=min(max(ev.get("offset_days", 3), 0), 7))
        timeline.append({
            **ev,
            "date": day.isoformat(),
            "day_label": day.strftime("%a %d %b"),
        })

    timeline.sort(key=lambda x: x["date"])
    return timeline[:12]
