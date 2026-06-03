"""Enhanced AI insights with prioritization, urgency ranking, confidence scoring, anomaly detection."""

from __future__ import annotations

import hashlib
from datetime import datetime
from typing import Any

# Import dynamic reasoning for contextual recommendations
try:
    from app.services.dynamic_reasoning import DynamicReasoning
    dynamic_reasoning_available = True
except ImportError:
    dynamic_reasoning_available = False


def _fp(formatted: dict) -> str:
    parts = [
        str(len(formatted.get("internships") or [])),
        str(len(formatted.get("scholarships") or [])),
        str(len((formatted.get("housing") or {}).get("listings") or [])),
        str((formatted.get("finance") or {}).get("verdict", "")),
        str(formatted.get("travel", {}).get("destination", "")),
    ]
    return hashlib.md5("|".join(parts).encode()).hexdigest()[:12]


def _calculate_confidence(
    data_source: str,
    data_quality: str = "medium",
    recency: str = "recent",
) -> str:
    """Calculate confidence score based on data source and quality."""
    confidence_map = {
        "api": {"high": "high", "medium": "medium", "low": "low"},
        "llm": {"high": "medium", "medium": "low", "low": "low"},
        "demo": {"high": "low", "medium": "low", "low": "low"},
    }
    return confidence_map.get(data_source, {}).get(data_quality, "medium")


def _detect_anomaly(formatted: dict, category: str) -> dict | None:
    """Detect anomalies in data patterns."""
    anomalies = []
    
    if category == "finance":
        budget = formatted.get("budget") or {}
        rent = budget.get("rent", 0)
        total = sum(v for v in budget.values() if isinstance(v, (int, float)))
        
        # Anomaly: Rent > 60% of budget
        if total and rent / total > 0.6:
            anomalies.append({
                "type": "budget_anomaly",
                "severity": "critical",
                "message": f"Rent at {rent/total*100:.0f}% of budget exceeds 60% threshold",
            })
    
    elif category == "career":
        jobs = formatted.get("internships") or []
        # Anomaly: No internships but career goal set
        if not jobs and formatted.get("user_context", {}).get("career_goal"):
            anomalies.append({
                "type": "opportunity_gap",
                "severity": "warning",
                "message": "Career goal set but no matching internships found",
            })
    
    elif category == "housing":
        listings = (formatted.get("housing") or {}).get("listings") or []
        # Anomaly: All listings too far
        far_listings = [l for l in listings if l.get("distance_km", 99) > 10]
        if listings and len(far_listings) == len(listings):
            anomalies.append({
                "type": "location_anomaly",
                "severity": "warning",
                "message": "All housing options are >10km from campus",
            })
    
    return anomalies[0] if anomalies else None


def _add(
    insights: list[dict],
    seen_titles: set[str],
    *,
    type_: str,
    title: str,
    message: str,
    priority: str,
    confidence: str = "medium",
    category: str = "general",
    urgency: str = "normal",
    anomaly: dict | None = None,
    actionable: bool = False,
    action_hint: str = "",
) -> None:
    key = title.strip().lower()
    if key in seen_titles:
        return
    seen_titles.add(key)
    
    insight = {
        "type": type_,
        "title": title,
        "message": message,
        "priority": priority,
        "confidence": confidence,
        "category": category,
        "urgency": urgency,
        "timestamp": datetime.now().isoformat(),
        "actionable": actionable,
        "action_hint": action_hint,
    }
    
    if anomaly:
        insight["anomaly"] = anomaly
        insight["anomaly_detected"] = True
    
    insights.append(insight)


def build_insights(formatted: dict, task_result: dict | None = None) -> list[dict]:
    """Return enhanced insights with prioritization, confidence scoring, and anomaly detection."""
    insights: list[dict] = []
    seen: set[str] = set()
    ctx = formatted.get("user_context") or {}
    
    # Generate contextual recommendations using dynamic reasoning
    if dynamic_reasoning_available and task_result:
        try:
            from app.memory.memory import memory
            user_id = task_result.get("user_id", "default")
            execution_history = memory.get_execution_history(user_id, limit=5)
            
            # Generate contextual recommendations
            current_task = task_result.get("intent", {}).get("summary", "") or task_result.get("summary", "")
            recommendations = DynamicReasoning.generate_contextual_recommendations(
                user_id, current_task, ctx, execution_history
            )
            
            # Add contextual recommendations as insights
            for rec in recommendations:
                _add(
                    insights,
                    seen,
                    type_="info",
                    title="Contextual recommendation",
                    message=rec.get("message", ""),
                    priority=rec.get("priority", "low"),
                    confidence="medium",
                    category="personalized",
                    urgency="normal",
                    actionable=rec.get("actionable", False),
                    action_hint="Based on your profile and history",
                )
        except Exception:
            pass  # Fall back to static insights if dynamic reasoning fails

    # Session delta with change detection
    fp = _fp(formatted)
    prev = formatted.get("_insights_fp") or ""
    if fp and prev and fp != prev:
        _add(
            insights,
            seen,
            type_="info",
            title="What changed since last run",
            message="CampusOS refreshed agent outputs based on your latest command and profile.",
            priority="medium",
            confidence="high",
            category="system",
            urgency="normal",
            actionable=False,
        )
    
    # Store fingerprint for next comparison
    formatted["_insights_fp"] = fp

    # Finance insights with anomaly detection
    finance = formatted.get("finance") or {}
    verdict = finance.get("verdict", "")
    budget = formatted.get("budget") or finance.get("breakdown") or {}
    total = sum(v for v in budget.values() if isinstance(v, (int, float)))
    rent = budget.get("rent", 0) if isinstance(budget.get("rent"), (int, float)) else 0
    
    finance_anomaly = _detect_anomaly(formatted, "finance")
    
    if verdict == "critical":
        _add(
            insights,
            seen,
            type_="danger",
            title="Urgent: critical budget pressure",
            message="Rent and essentials exceed safe limits. Review Finance tab and apply for scholarships this week.",
            priority="high",
            confidence=_calculate_confidence("api", "high"),
            category="finance",
            urgency="critical",
            anomaly=finance_anomaly,
            actionable=True,
            action_hint="Review Finance tab → Apply for scholarships",
        )
    elif total and rent and rent / total > 0.5:
        _add(
            insights,
            seen,
            type_="warning",
            title="Rent above 50% of monthly budget",
            message=f"Rent uses {rent / total * 100:.0f}% of ₹{int(total):,} — consider cheaper PG options or scholarships.",
            priority="high",
            confidence=_calculate_confidence("api", "high"),
            category="finance",
            urgency="high",
            anomaly=finance_anomaly,
            actionable=True,
            action_hint="Compare housing options → Check scholarships",
        )

    # Scholarship insights with deadline urgency
    scholarships = formatted.get("scholarships") or []
    urgent = [s for s in scholarships if s.get("deadline_urgency") == "high"]
    if urgent:
        s = urgent[0]
        deadline_days = _days_until_deadline(s.get("deadline", ""))
        urgency_level = "critical" if deadline_days <= 3 else "high"
        
        _add(
            insights,
            seen,
            type_="warning",
            title="Scholarship deadline — act now",
            message=f"{s.get('name', 'Scheme')}: gather documents and apply before {s.get('deadline', 'deadline')}.",
            priority="high",
            confidence=_calculate_confidence("api", "high"),
            category="government",
            urgency=urgency_level,
            actionable=True,
            action_hint="Gather documents → Apply via NSP portal",
        )
    elif scholarships:
        _add(
            insights,
            seen,
            type_="info",
            title=f"{len(scholarships)} schemes match your profile",
            message="Open Government tab for NSP-ready actions and document checklist.",
            priority="medium",
            confidence=_calculate_confidence("api", "medium"),
            category="government",
            urgency="normal",
            actionable=True,
            action_hint="Review Government tab → Check eligibility",
        )

    # Career insights with opportunity gap detection
    jobs = formatted.get("internships") or []
    career_anomaly = _detect_anomaly(formatted, "career")
    
    if jobs:
        city = ctx.get("city", "your city")
        course = ctx.get("course", "your program")
        avg_stipend = sum(j.get("stipend_inr", 0) for j in jobs if j.get("stipend_inr")) / len(jobs) if jobs else 0
        
        _add(
            insights,
            seen,
            type_="info",
            title=f"{len(jobs)} internship matches",
            message=f"Based on {course} in {city}, avg stipend ₹{avg_stipend:,.0f}. Compare and apply from Career tab.",
            priority="medium",
            confidence=_calculate_confidence("api", "medium"),
            category="career",
            urgency="normal",
            anomaly=career_anomaly,
            actionable=True,
            action_hint="Review internships → Tailor resume",
        )
    elif career_anomaly:
        _add(
            insights,
            seen,
            type_="warning",
            title="Career opportunity gap detected",
            message=career_anomaly.get("message", "No internships match your profile"),
            priority="medium",
            confidence=_calculate_confidence("llm", "medium"),
            category="career",
            urgency="normal",
            anomaly=career_anomaly,
            actionable=True,
            action_hint="Update career goals → Expand search criteria",
        )

    # Housing insights with location anomaly detection
    listings = (formatted.get("housing") or {}).get("listings") or []
    housing_anomaly = _detect_anomaly(formatted, "housing")
    
    if listings:
        best = min(listings, key=lambda x: x.get("distance_km") or 99)
        avg_rent = sum(l.get("rent", 0) for l in listings if l.get("rent")) / len(listings) if listings else 0
        
        _add(
            insights,
            seen,
            type_="success",
            title="Top commute pick identified",
            message=f"{best.get('name', 'Listing')} — ~{best.get('distance_km', '?')} km from campus. Avg rent ₹{avg_rent:,.0f}.",
            priority="medium",
            confidence=_calculate_confidence("api", "medium"),
            category="housing",
            urgency="normal",
            anomaly=housing_anomaly,
            actionable=True,
            action_hint="View map → Schedule visit",
        )

    # Travel insights
    travel = formatted.get("travel") or {}
    if travel.get("destination"):
        meta = travel.get("route_meta") or {}
        _add(
            insights,
            seen,
            type_="info",
            title=f"Trip ready: {travel.get('destination')}",
            message=(
                f"₹{travel.get('budget_inr', '—')} budget · {meta.get('distance_km', '?')} km · "
                f"ETA {meta.get('eta_text', '—')} — see Travel map."
            ),
            priority="low",
            confidence=_calculate_confidence("llm", "medium"),
            category="travel",
            urgency="low",
            actionable=True,
            action_hint="Review itinerary → Book transport",
        )

    # Orchestrator summary
    if task_result and task_result.get("summary"):
        agents_activated = task_result.get("agents_activated", [])
        _add(
            insights,
            seen,
            type_="info",
            title="CampusOS orchestration summary",
            message=f"{len(agents_activated)} agents collaborated: {task_result['summary'][:150]}",
            priority="medium",
            confidence="high",
            category="system",
            urgency="normal",
            actionable=False,
        )

    # Sort by priority, urgency, and confidence
    priority_order = {"high": 0, "medium": 1, "low": 2}
    urgency_order = {"critical": 0, "high": 1, "normal": 2, "low": 3}
    confidence_order = {"high": 0, "medium": 1, "low": 2}
    
    insights.sort(key=lambda x: (
        priority_order.get(x.get("priority", "low"), 9),
        urgency_order.get(x.get("urgency", "normal"), 3),
        confidence_order.get(x.get("confidence", "medium"), 2),
        x.get("title", "")
    ))
    
    return insights[:8]


def _days_until_deadline(deadline: str) -> int:
    """Calculate days until deadline."""
    try:
        from datetime import datetime
        if deadline.lower() in ("rolling", "n/a", ""):
            return 999
        # Try common date formats
        for fmt in ["%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y"]:
            try:
                dl = datetime.strptime(deadline, fmt)
                days = (dl - datetime.now()).days
                return max(0, days)
            except ValueError:
                continue
        return 30  # Default fallback
    except Exception:
        return 30
