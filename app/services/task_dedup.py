"""Semantic task deduplication for CampusOS Action Center."""

from __future__ import annotations

import re
from difflib import SequenceMatcher
from typing import Any

PRIORITY_RANK = {"high": 0, "medium": 1, "low": 2}

# Category clusters → canonical merged action when multiple tasks match
CLUSTER_CANONICAL: dict[str, dict[str, Any]] = {
    "housing": {
        "keywords": (
            "hostel", "pg", "housing", "visit", "commute", "route", "accommodation",
            "flat", "rent", "campus", "shortlist",
        ),
        "text": "🏠 Visit shortlisted housing and verify commute to campus",
        "icon": "🏠",
        "agent": "housing",
        "category": "housing",
        "priority": "medium",
        "due_days": 4,
        "depends_on": ["finance"],
    },
    "finance": {
        "keywords": ("budget", "rent", "alert", "savings", "spend", "allocation", "50%"),
        "text": "💰 Review budget allocation and set rent alerts",
        "icon": "💰",
        "agent": "finance",
        "category": "finance",
        "priority": "high",
        "due_days": 1,
    },
    "academic": {
        "keywords": ("study", "week", "calendar", "exam", "plan", "sync", "semester", "ml"),
        "text": "📚 Sync Week 1 study blocks to your calendar",
        "icon": "📚",
        "agent": "academic",
        "category": "academic",
        "priority": "medium",
        "due_days": 2,
    },
    "travel": {
        "keywords": ("transport", "book", "trip", "hostel", "travel", "itinerary", "return"),
        "text": "✈️ Book transport and confirm stay for your trip",
        "icon": "✈️",
        "agent": "travel",
        "category": "travel",
        "priority": "medium",
        "due_days": 10,
        "depends_on": ["finance"],
    },
    "government": {
        "keywords": ("scholarship", "nsp", "register", "documents", "submit", "portal", "scheme"),
        "text": "🏛 Complete scholarship registration and document upload",
        "icon": "🏛",
        "agent": "government",
        "category": "government",
        "priority": "high",
        "due_days": 14,
    },
    "career": {
        "keywords": ("apply", "internship", "resume", "linkedin", "company", "stipend"),
        "text": "💼 Apply to matched internships with tailored resume",
        "icon": "💼",
        "agent": "career",
        "category": "career",
        "priority": "high",
        "due_days": 5,
    },
}


def normalize_text(text: str) -> str:
    t = (text or "").lower().strip()
    t = re.sub(r"[^\w\s]", " ", t)
    return re.sub(r"\s+", " ", t)


def _similarity(a: str, b: str) -> float:
    if not a or not b:
        return 0.0
    return SequenceMatcher(None, a, b).ratio()


def _detect_cluster(text: str) -> str | None:
    norm = normalize_text(text)
    best_key, best_score = None, 0
    for key, cfg in CLUSTER_CANONICAL.items():
        hits = sum(1 for kw in cfg["keywords"] if kw in norm)
        if hits > best_score:
            best_score = hits
            best_key = key
    return best_key if best_score > 0 else None


def _pick_priority(p1: str, p2: str) -> str:
    return p1 if PRIORITY_RANK.get(p1, 9) <= PRIORITY_RANK.get(p2, 9) else p2


def deduplicate_tasks(tasks: list[dict[str, Any]], fuzzy_threshold: float = 0.72) -> list[dict[str, Any]]:
    """
    Merge semantically similar tasks.
    - cluster by domain keywords
    - fuzzy match within cluster
    - emit one canonical task per cluster (highest priority wins)
    """
    if not tasks:
        return []

    buckets: dict[str, list[dict]] = {}
    misc: list[dict] = []

    for task in tasks:
        text = task.get("text") or ""
        cluster = task.get("cluster") or _detect_cluster(text) or task.get("category")
        if cluster and cluster in CLUSTER_CANONICAL:
            buckets.setdefault(cluster, []).append(task)
        else:
            misc.append(task)

    merged: list[dict] = []

    FORCE_MERGE_CLUSTERS = {"housing", "finance", "academic", "travel"}

    for cluster, items in buckets.items():
        if len(items) == 1:
            merged.append(items[0])
            continue

        if cluster not in FORCE_MERGE_CLUSTERS:
            seen_c: list[str] = []
            for item in items:
                norm = normalize_text(item.get("text", ""))
                if any(_similarity(norm, s) >= fuzzy_threshold for s in seen_c):
                    continue
                seen_c.append(norm)
                merged.append(item)
            continue

        canon = CLUSTER_CANONICAL[cluster]
        best_priority = "low"
        due_days = canon.get("due_days", 7)
        sources: list[str] = []
        task_id = items[0].get("id")

        for item in items:
            best_priority = _pick_priority(best_priority, item.get("priority", "medium"))
            sources.append(item.get("text", ""))
            if PRIORITY_RANK.get(item.get("priority", "low"), 9) < PRIORITY_RANK.get(best_priority, 9):
                task_id = item.get("id", task_id)

        dates = [i.get("due_date") for i in items if i.get("due_date")]
        merged.append({
            "id": task_id or cluster,
            "text": canon["text"],
            "category": canon["category"],
            "agent": canon["agent"],
            "icon": canon["icon"],
            "priority": best_priority if best_priority != "low" else canon["priority"],
            "due_date": min(dates) if dates else items[0].get("due_date"),
            "due_days": due_days,
            "completed": all(i.get("completed") for i in items),
            "cluster": cluster,
            "merged_from": sources[:5],
            "depends_on": canon.get("depends_on", []),
            "quick_action": items[0].get("quick_action"),
        })

    # Fuzzy dedupe misc + avoid duplicates against merged
    seen_norm: list[str] = [normalize_text(m["text"]) for m in merged]
    for task in misc:
        norm = normalize_text(task.get("text", ""))
        if not norm:
            continue
        duplicate = False
        for existing in seen_norm:
            if norm == existing or _similarity(norm, existing) >= fuzzy_threshold:
                duplicate = True
                break
        if duplicate:
            continue
        seen_norm.append(norm)
        merged.append(task)

    merged.sort(key=lambda t: (PRIORITY_RANK.get(t.get("priority", "low"), 9), t.get("due_date", "z")))
    return merged
