"""Strict JSON output contracts for CampusOS agents."""

JSON_RULES = (
    "Return ONLY valid JSON. No markdown, no code fences, no explanation outside JSON."
)

FINANCE_JSON_SCHEMA = """{
  "monthly_budget_inr": number,
  "breakdown": {"rent": number, "food": number, "transport": number, "study": number, "emergency": number, "leisure": number},
  "total_inr": number,
  "city": string,
  "verdict": "comfortable" | "tight" | "critical",
  "savings_tips": [string],
  "risk_flags": [string]
}"""

HOUSING_JSON_SCHEMA = """{
  "destination": {"name": string, "lat": number|null, "lon": number|null},
  "accommodation_type": string,
  "area_overview": string,
  "listings": [{
    "name": string, "type": string, "area": string,
    "rent_inr": string, "distance_km": number,
    "lat": number|null, "lon": number|null,
    "safety_tip": string
  }],
  "commute_tips": [string],
  "booking_checklist": [string]
}"""

CAREER_JSON_SCHEMA = """{
  "role": string, "location": string,
  "internships": [{
    "title": string, "company": string, "location": string,
    "stipend": string, "duration": string, "deadline": string,
    "skills": [string], "apply_link": string
  }],
  "skill_roadmap_weeks": [{"week": number, "focus": string, "tasks": [string]}],
  "application_tips": [string]
}"""

ACADEMIC_JSON_SCHEMA = """{
  "title": string, "total_days": number, "daily_hours": number,
  "weeks": [{"week": number, "topics": [string], "goals": [string]}],
  "daily_routine": {"morning": string, "afternoon": string, "evening": string},
  "priority_topics": [{"name": string, "importance": string, "hours": number}],
  "tips": [string]
}"""

GOVERNMENT_JSON_SCHEMA = """{
  "personalized_summary": string,
  "scholarships": [{
    "name": string, "provider": string, "amount": string,
    "eligibility": string, "deadline": string, "documents": [string],
    "why_match": string, "eligibility_reason": string,
    "missing_documents": [string], "next_action": string,
    "deadline_urgency": "high"|"medium"|"low",
    "scheme_type": "central"|"state"|"institutional",
    "state_match": string, "application_progress": number,
    "apply_url": string, "official_url": string, "pdf_url": string, "track_url": string
  }],
  "application_steps": [string],
  "tips": [string]
}"""

TRAVEL_JSON_SCHEMA = """{
  "destination": string, "days": number, "budget_inr": number,
  "accommodation_type": string,
  "stays": [{
    "name": string, "area": string, "price_per_night_inr": number,
    "lat": number|null, "lon": number|null
  }],
  "itinerary": [{"day": number, "morning": string, "afternoon": string, "evening": string}],
  "budget_split": {"stay": number, "food": number, "transport": number, "activities": number},
  "attractions": [{"name": string, "entry_fee_inr": number, "duration_hours": number}],
  "tips": [string]
}"""
