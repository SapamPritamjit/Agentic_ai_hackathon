"""Shared user context — single source of truth for all agents."""

from __future__ import annotations

import hashlib
import json
import re
from typing import Any

from pydantic import BaseModel, Field

from app.memory.memory import memory

# City → state (India) for scholarship / scheme matching
CITY_TO_STATE: dict[str, str] = {
    "imphal": "Manipur",
    "bangalore": "Karnataka",
    "bengaluru": "Karnataka",
    "mumbai": "Maharashtra",
    "delhi": "Delhi",
    "new delhi": "Delhi",
    "hyderabad": "Telangana",
    "chennai": "Tamil Nadu",
    "kolkata": "West Bengal",
    "pune": "Maharashtra",
    "jaipur": "Rajasthan",
    "lucknow": "Uttar Pradesh",
    "patna": "Bihar",
    "guwahati": "Assam",
    "shillong": "Meghalaya",
    "kochi": "Kerala",
    "ahmedabad": "Gujarat",
    "chandigarh": "Chandigarh",
    "indore": "Madhya Pradesh",
    "bhopal": "Madhya Pradesh",
    "ranchi": "Jharkhand",
    "dehradun": "Uttarakhand",
}


class UserContext(BaseModel):
    user_id: str
    city: str = ""
    university: str = ""
    course: str = ""
    monthly_budget: float = 0.0
    name: str = ""
    career_goal: str = ""
    state: str = ""
    category: str = ""  # e.g. general, obc, sc, st — parsed from task if present
    income_bracket: str = ""  # derived from budget

    def fingerprint(self) -> str:
        raw = f"{self.user_id}|{self.city}|{self.university}|{self.course}|{self.monthly_budget}"
        return hashlib.sha256(raw.encode()).hexdigest()[:16]

    def to_prompt_block(self) -> str:
        return json.dumps(self.model_dump(), indent=2)

    def location_label(self) -> str:
        if self.university and self.city:
            return f"{self.university}, {self.city}"
        return self.university or self.city or "your city"


def _parse_category(text: str) -> str:
    t = text.lower()
    for cat in ("obc", "sc/st", "sc st", "scheduled caste", "scheduled tribe", "minority", "ews", "general"):
        if cat in t:
            return cat.replace(" ", "_").upper() if cat != "general" else "General"
    return "General"


def _income_bracket(budget: float) -> str:
    if budget <= 0:
        return "unknown"
    if budget < 12000:
        return "low"
    if budget < 25000:
        return "moderate"
    return "comfortable"


def resolve_user_context(
    user_id: str,
    user_input: str = "",
    overrides: dict[str, Any] | None = None,
) -> UserContext:
    """Build context from profile + optional overrides + task hints. Never hardcode a default city."""
    profile = memory.get_user_profile(user_id) or {}
    if overrides:
        profile = {**profile, **{k: v for k, v in overrides.items() if v is not None}}

    city = (profile.get("city") or "").strip()
    university = (profile.get("university") or "").strip()
    course = (profile.get("course") or "").strip()
    budget = float(profile.get("monthly_budget") or 0)

    # Parse city/university from task if profile empty
    if user_input and not city:
        city = _extract_city_from_text(user_input) or city
    if user_input and not university:
        university = _extract_university_from_text(user_input) or university
    if user_input and budget <= 0:
        budget = _extract_budget_from_text(user_input) or budget

    state = CITY_TO_STATE.get(city.lower(), "") if city else ""
    category = _parse_category(user_input or "")

    ctx = UserContext(
        user_id=user_id,
        city=city,
        university=university,
        course=course or "B.Tech",
        monthly_budget=budget,
        name=(profile.get("name") or "").strip(),
        career_goal=(profile.get("career_goal") or "").strip(),
        state=state,
        category=category,
        income_bracket=_income_bracket(budget),
    )
    return ctx


def _extract_city_from_text(text: str) -> str:
    t = text.lower()
    for key, proper in {
        "imphal": "Imphal",
        "manipur": "Imphal",
        "bangalore": "Bangalore",
        "bengaluru": "Bangalore",
        "mumbai": "Mumbai",
        "delhi": "Delhi",
        "hyderabad": "Hyderabad",
        "chennai": "Chennai",
        "pune": "Pune",
        "kolkata": "Kolkata",
        "jaipur": "Jaipur",
        "kochi": "Kochi",
        "guwahati": "Guwahati",
    }.items():
        if key in t:
            return proper
    return ""


def _extract_university_from_text(text: str) -> str:
    m = re.search(
        r"(?:at|from|in)\s+([A-Z][A-Za-z\s&]{2,40}(?:University|Institute|College|MTU|IIT|NIT))",
        text,
        re.I,
    )
    if m:
        return m.group(1).strip()
    if "mtu" in text.lower():
        return "MTU"
    return ""


def _extract_budget_from_text(text: str) -> float:
    m = re.search(r"₹?\s*(\d{1,3}(?:,\d{3})*|\d+)", text)
    if m:
        return float(m.group(1).replace(",", ""))
    return 0.0


def set_active_context(user_id: str, ctx: UserContext) -> None:
    memory.store_working(user_id, "_user_context", ctx.model_dump())
    memory.store_working(user_id, "_context_fingerprint", {"hash": ctx.fingerprint()})


def get_user_context(user_id: str) -> UserContext:
    stored = memory.get_working(user_id, "_user_context")
    if stored and stored.get("user_id"):
        return UserContext(**{k: v for k, v in stored.items() if k in UserContext.model_fields})
    return resolve_user_context(user_id)
