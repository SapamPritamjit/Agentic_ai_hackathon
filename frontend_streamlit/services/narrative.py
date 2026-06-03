"""Contextual AI narratives for module intros."""

from __future__ import annotations


def _ctx(formatted: dict) -> dict:
    return formatted.get("user_context") or {}


def career_intro(formatted: dict) -> str:
    ctx = _ctx(formatted)
    jobs = formatted.get("internships") or (formatted.get("career") or {}).get("internships") or []
    n = len(jobs)
    if not n:
        return "CampusOS is scanning roles aligned with your profile — run a career-focused command to populate matches."
    city = ctx.get("city") or "your city"
    course = ctx.get("course") or "your program"
    budget = int(ctx.get("monthly_budget") or 0)
    budget_clause = f" and ₹{budget:,}/month budget" if budget else ""
    skills = ", ".join((jobs[0].get("skills") or [])[:3]) or "your core skills"
    return (
        f"Based on your **{course}** profile, **{city}** preference{budget_clause}, "
        f"and skills like **{skills}**, CampusOS found **{n} internship{'s' if n != 1 else ''}** "
        f"matching your commute range and stipend expectations."
    )


def housing_intro(formatted: dict) -> str:
    ctx = _ctx(formatted)
    h = formatted.get("housing") or {}
    listings = h.get("listings") or []
    n = len(listings)
    if not n:
        return "Set your university and city, then ask for PG/hostel options — CampusOS will map commute routes to campus."
    uni = ctx.get("university") or "your university"
    city = ctx.get("city") or "your city"
    budget = int(ctx.get("monthly_budget") or 0)
    return (
        f"For **{uni}** in **{city}** with a **₹{budget:,}/month** budget, "
        f"CampusOS shortlisted **{n} stays** with distance, rent, and safety signals — "
        f"use the map to verify walking time to campus."
    )


def travel_intro(formatted: dict) -> str:
    ctx = _ctx(formatted)
    tr = formatted.get("travel") or {}
    if not tr.get("destination"):
        return "Ask for a weekend trip plan — CampusOS will build routes, stays, fares, and a day-by-day itinerary."
    dest = tr.get("destination")
    days = tr.get("days", 2)
    budget = tr.get("budget_inr", "—")
    city = ctx.get("city") or "your city"
    safety = tr.get("safety_score")
    safety_txt = f" Safety score: **{safety}/10**." if safety else ""
    return (
        f"AI Travel Planner: **{days}-day** trip from **{city}** to **{dest}** "
        f"within **₹{budget}** budget.{safety_txt} Routes, hubs, and stays are on the map below."
    )


def government_intro(formatted: dict) -> str:
    ctx = _ctx(formatted)
    scholarships = formatted.get("scholarships") or []
    n = len(scholarships)
    if not n:
        return "Mention your category (OBC/SC/ST) and income bracket — CampusOS will match central and state schemes."
    cat = ctx.get("category") or "General"
    state = ctx.get("state") or ctx.get("city") or "your state"
    urgent = sum(1 for s in scholarships if s.get("deadline_urgency") == "high")
    urgent_txt = f" **{urgent} urgent deadline(s)** detected." if urgent else ""
    return (
        f"For **{cat}** students in **{state}**, CampusOS matched **{n} schemes** "
        f"with document checklists and NSP-ready actions.{urgent_txt}"
    )


def academic_intro(formatted: dict) -> str:
    ctx = _ctx(formatted)
    ac = formatted.get("academic") or {}
    weeks = ac.get("weeks") or []
    if not weeks:
        return "Request a semester or exam study plan — CampusOS will build a weekly roadmap tied to your course load."
    course = ctx.get("course") or "your course"
    return (
        f"Personalized **{len(weeks)}-week** study OS for **{course}**: "
        f"**{ac.get('daily_hours', '—')}h/day** · **{ac.get('total_days', '—')} days** — "
        f"urgent topics are highlighted first."
    )


def finance_intro(formatted: dict) -> str:
    ctx = _ctx(formatted)
    finance = formatted.get("finance") or {}
    budget = formatted.get("budget") or finance.get("breakdown") or {}
    total = sum(v for v in budget.values() if isinstance(v, (int, float)))
    city = ctx.get("city") or "your city"
    verdict = finance.get("verdict", "balanced")
    return (
        f"Monthly student finance for **{city}**: **₹{int(total):,}** planned "
        f"({verdict} mode). Rent, food, and savings are tracked against your profile budget."
    )
