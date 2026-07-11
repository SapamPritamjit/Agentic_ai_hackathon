"""Context-aware fallbacks and demo payloads — no hardcoded Bangalore/Goa."""

from __future__ import annotations

from app.core.user_context import UserContext
from app.services.scholarship_links import enrich_scholarship_urls
from app.tools.route_tool import route_tool


def _budget_split(total: float) -> dict[str, int]:
    if total <= 0:
        total = 15000
    return {
        "rent": int(total * 0.50),
        "food": int(total * 0.25),
        "transport": int(total * 0.10),
        "study": int(total * 0.05),
        "emergency": int(total * 0.05),
        "leisure": int(total * 0.05),
    }


def generate_finance(ctx: UserContext) -> dict:
    total = ctx.monthly_budget or 15000
    breakdown = _budget_split(total)
    rent_pct = breakdown["rent"] / total * 100
    verdict = "comfortable" if rent_pct <= 45 else ("tight" if rent_pct <= 55 else "critical")
    return {
        "monthly_budget_inr": int(total),
        "breakdown": breakdown,
        "total_inr": int(total),
        "city": ctx.city or "your city",
        "verdict": verdict,
        "savings_tips": [
            f"Use local student transport in {ctx.city} to cut commute costs",
            "Cook 2–3 meals/week to reduce food spend",
            "Track rent vs 50% budget rule weekly",
        ],
        "risk_flags": ["Rent above 50% of budget"] if rent_pct > 50 else [],
    }


def _housing_listing(
    name: str,
    area: str,
    rent_lo: int,
    rent_hi: int,
    dist: float,
    lat: float,
    lon: float,
    ltype: str,
    safety: float,
    rating: float,
    tip: str,
) -> dict:
    return {
        "name": name,
        "type": ltype,
        "area": area,
        "rent_inr": f"₹{rent_lo:,}" if rent_lo == rent_hi else f"₹{rent_lo:,}–{rent_hi:,}",
        "distance_km": dist,
        "lat": lat,
        "lon": lon,
        "safety_score": safety,
        "rating": rating,
        "walk_minutes": max(8, int(dist * 12)),
        "metro_nearby": dist < 2.0,
        "food_access": "Grocery + mess within 500m",
        "safety_tip": tip,
    }


def generate_housing(ctx: UserContext) -> dict:
    city = ctx.city or "your city"
    uni = ctx.university or f"campus in {city}"
    budget = ctx.monthly_budget or 15000
    rent_hi = int(budget * 0.45)
    rent_lo = int(budget * 0.35)
    from app.services.map_preview import coords_for_label

    campus_coords = coords_for_label(city) or coords_for_label(uni) or (17.385, 78.486)
    clat, clon = campus_coords
    dest = {"name": uni, "lat": clat, "lon": clon}

    if "hyderabad" in city.lower():
        listings = [
            _housing_listing(
                "Sri Lakshmi PG — Gachibowli",
                "Gachibowli, near ORR",
                rent_lo, rent_hi, 1.8, clat + 0.012, clon - 0.008,
                "PG", 8.4, 4.2, "Gated entry; verify power backup",
            ),
            _housing_listing(
                "Campus Stay Hostel — Kukatpally",
                "Kukatpally Housing Board",
                rent_lo, int(rent_hi * 0.9), 3.2, clat + 0.025, clon + 0.01,
                "hostel", 7.8, 3.9, "Check mess timings; near JNTU metro",
            ),
            _housing_listing(
                "Tech Hub Residency — Madhapur",
                "Madhapur HITEC corridor",
                int(rent_lo * 1.05), int(rent_hi * 1.1), 4.1, clat + 0.018, clon + 0.015,
                "PG", 8.0, 4.0, "Popular with IT interns; negotiate 6-month lease",
            ),
        ]
    else:
        listings = [
            _housing_listing(
                f"Student PG near {uni}",
                f"{city} — campus road",
                rent_lo, rent_hi, 2.5, clat + 0.01, clon + 0.008,
                "PG", 7.5, 3.8, "Visit in person; verify with university security",
            ),
            _housing_listing(
                f"Shared hostel — {city}",
                f"{city} student area",
                rent_lo, rent_lo, 3.8, clat + 0.02, clon - 0.01,
                "hostel", 7.2, 3.6, "Check mess quality and curfew rules",
            ),
        ]
    return {
        "destination": dest,
        "accommodation_type": "PG",
        "area_overview": (
            f"Student accommodation options near {uni} in {city}. "
            f"Target rent ₹{rent_lo:,}–{rent_hi:,}/month based on your ₹{int(budget):,} budget."
        ),
        "listings": listings,
        "commute_tips": [
            f"Ask seniors at {uni} for trusted PG listings",
            "Use Google Maps to verify walking distance to campus",
            f"Negotiate rent for 6-month stays in {city}",
        ],
        "booking_checklist": [
            "Visit PG with a parent or senior",
            "Read deposit/refund policy",
            "Test WiFi for online classes",
            "Confirm water and power backup",
        ],
    }


def generate_career(ctx: UserContext) -> dict:
    city = ctx.city or "your city"
    course = ctx.course or "B.Tech CSE"
    role = "Software Intern"
    if "ai" in course.lower() or "ml" in course.lower() or "data" in course.lower():
        role = "AI/ML Intern"
    elif "ece" in course.lower():
        role = "Electronics Intern"
    elif "mca" in course.lower():
        role = "Software Developer Intern"
    loc = city
    if "hyderabad" in city.lower():
        companies = [
            ("Python Developer Intern", "Early-stage SaaS — HITEC City", "₹18,000–25,000/month"),
            ("Data Analyst Intern", "Health-tech startup — Gachibowli", "₹15,000–22,000/month"),
        ]
    else:
        companies = [
            (f"{role}", f"Local tech firm — {city}", f"₹{int((ctx.monthly_budget or 15000) * 0.8):,}/month"),
            (f"{course} Trainee", f"Regional employer — {ctx.state or city}", "₹12,000–18,000/month"),
        ]
    return {
        "role": role,
        "location": loc,
        "internships": [
            {
                "title": companies[0][0],
                "company": companies[0][1],
                "location": loc,
                "stipend": companies[0][2],
                "duration": "3–6 months",
                "deadline": "15 Jun 2026",
                "skills": ["Python", "Git", "SQL"],
                "apply_link": "https://www.linkedin.com/jobs/search/?keywords=intern&location=Hyderabad",
            },
            {
                "title": companies[1][0],
                "company": companies[1][1],
                "location": loc,
                "stipend": companies[1][2],
                "duration": "2–4 months",
                "deadline": "Rolling",
                "skills": ["Communication", "Excel", course.split()[0] if course else "Core"],
                "apply_link": "https://internshala.com/internships/in-hyderabad",
            },
        ],
        "skill_roadmap_weeks": [
            {"week": 1, "focus": f"{course} fundamentals", "tasks": ["Revise syllabus week 1", "1 mini project"]},
            {"week": 2, "focus": "Portfolio + applications", "tasks": [f"Apply to 5 roles in {city}", "Update resume"]},
            {"week": 3, "focus": "Interview prep", "tasks": ["Mock interviews", "GitHub README polish"]},
        ],
        "application_tips": [
            f"Search '{role} {city}' on LinkedIn and Internshala",
            f"Highlight {course} projects on resume",
            "Ask placement cell at " + (ctx.university or "your college"),
        ],
    }


def generate_academic(ctx: UserContext) -> dict:
    course = ctx.course or "your course"
    if "mba" in course.lower() or "management" in course.lower():
        return {
            "title": "30-Day AI/ML Upskilling Plan for MBA Students",
            "total_days": 30,
            "daily_hours": 3,
            "recommended_courses": [
                {
                    "name": "Machine Learning Specialization",
                    "provider": "DeepLearning.AI / Stanford Online",
                    "why": "Best foundation for supervised learning, model evaluation, and practical ML vocabulary.",
                    "priority": "high",
                },
                {
                    "name": "Google Data Analytics or IBM Data Analyst Professional Certificate",
                    "provider": "Coursera",
                    "why": "Builds SQL, dashboards, and business analytics skills useful for MBA internships.",
                    "priority": "high",
                },
                {
                    "name": "AI for Everyone",
                    "provider": "DeepLearning.AI",
                    "why": "Connects AI strategy, product thinking, and business use cases.",
                    "priority": "medium",
                },
            ],
            "weeks": [
                {
                    "week": 1,
                    "topics": ["Python basics", "Pandas", "Business datasets"],
                    "goals": ["Clean one sales/marketing dataset", "Publish notebook on GitHub"],
                },
                {
                    "week": 2,
                    "topics": ["Statistics", "Regression", "Classification"],
                    "goals": ["Build churn or demand prediction model", "Explain metrics in business terms"],
                },
                {
                    "week": 3,
                    "topics": ["SQL", "Power BI/Tableau", "Model storytelling"],
                    "goals": ["Create dashboard", "Write 1-page insight memo"],
                },
                {
                    "week": 4,
                    "topics": ["ML project", "Resume", "Interview prep"],
                    "goals": ["Finish portfolio project", "Apply to analytics/AI product internships"],
                },
            ],
            "daily_routine": {
                "morning": "Python or SQL practice (60m)",
                "afternoon": "Course lesson + notes (60m)",
                "evening": "Portfolio project or dashboard (60m)",
            },
            "priority_topics": [
                {"name": "Python for data analysis", "importance": "high", "hours": 12},
                {"name": "SQL and dashboards", "importance": "high", "hours": 10},
                {"name": "ML basics for business decisions", "importance": "high", "hours": 12},
            ],
            "tips": [
                f"Use {ctx.university or 'your university'} projects to frame AI/ML as business impact.",
                "Target analytics, AI product, growth, and operations internships first.",
            ],
        }
    return {
        "title": f"30-Day Study Plan — {course}",
        "total_days": 30,
        "daily_hours": 4,
        "weeks": [
            {"week": 1, "topics": ["Syllabus map", "Core concepts"], "goals": [f"Cover unit 1 for {course}"]},
            {"week": 2, "topics": ["Problem solving", "Assignments"], "goals": ["Daily practice set"]},
            {"week": 3, "topics": ["Revision", "Weak topics"], "goals": ["Mock test 1"]},
            {"week": 4, "topics": ["Final revision", "Exam strategy"], "goals": ["Full mock exam"]},
        ],
        "daily_routine": {
            "morning": "Theory + notes (2h)",
            "afternoon": "Practice problems (1h)",
            "evening": "Revision flashcards (1h)",
        },
        "priority_topics": [
            {"name": "High-weightage units", "importance": "high", "hours": 10},
            {"name": "Previous year questions", "importance": "high", "hours": 8},
        ],
        "tips": [
            f"Sync plan with {ctx.university or 'college'} exam dates",
            "Study in blocks aligned with class schedule",
        ],
    }


def _scholarship_template(
    name: str,
    provider: str,
    amount: str,
    eligibility: str,
    deadline: str,
    documents: list[str],
    ctx: UserContext,
    why_match: str,
    scheme_type: str = "state",
    url_scheme_key: str = "state",
) -> dict:
    base = {
        "name": name,
        "provider": provider,
        "amount": amount,
        "eligibility": eligibility,
        "deadline": deadline,
        "documents": documents,
        "why_match": why_match,
        "eligibility_reason": why_match,
        "scheme_type": scheme_type,
        "state_match": ctx.state or ctx.city,
        "missing_documents": [],
        "next_action": "Register on NSP and gather documents listed below",
        "deadline_urgency": "high" if "oct" in deadline.lower() or "jan" in deadline.lower() else "medium",
        "application_progress": 0,
        "documents_checklist": {d: False for d in documents},
    }
    return enrich_scholarship_urls({**base, "url_scheme_key": url_scheme_key})


def generate_government(ctx: UserContext) -> dict:
    state = ctx.state or ctx.city or "your state"
    city = ctx.city or "your city"
    uni = ctx.university or "your university"
    course = ctx.course or "B.Tech"
    cat = ctx.category or "General"
    income = ctx.income_bracket

    scholarships = []

    # Central schemes
    scholarships.append(
        _scholarship_template(
            "National Scholarship Portal (NSP) — Post Matric",
            "Government of India",
            "Up to ₹20,000/year (varies by category)",
            f"{cat} students; family income within scheme limits; enrolled in {course}",
            "Varies by state — typically Oct–Jan",
            ["Aadhaar", "Income certificate", "Caste/category certificate (if applicable)", "Mark sheets", "Bank passbook"],
            ctx,
            f"You are studying {course} at {uni} in {city}. NSP central schemes apply nationwide for eligible {cat} students.",
            "central",
            "nsp",
        )
    )

    # State-specific
    if state == "Manipur":
        scholarships.append(
            _scholarship_template(
                "Manipur State Merit Scholarship",
                "Government of Manipur",
                "Up to ₹30,000/year",
                f"Domicile in Manipur; pursuing {course}; minimum 60% in previous exam",
                "December 31 (typical cycle — verify on state portal)",
                ["Domicile certificate", "Mark sheets", "Admission letter from " + uni, "Income certificate"],
                ctx,
                f"Matches your profile: student in {city}, {state}, enrolled at {uni} for {course}.",
                "state",
                "manipur_merit",
            )
        )
        scholarships.append(
            _scholarship_template(
                "North Eastern Council (NEC) Scholarship",
                "NEC / MDoNER",
                "₹30,000–50,000/year",
                f"Students from NE states including Manipur; {course} programs",
                "Rolling — check necouncil.gov.in",
                ["Domicile proof", "NE state certificate", "Institute verification", "Aadhaar"],
                ctx,
                f"Imphal/{state} students at {uni} are primary targets for NEC funding.",
                "central",
                "nec",
            )
        )
    else:
        scholarships.append(
            _scholarship_template(
                f"{state} State Higher Education Scholarship",
                f"Government of {state}",
                "₹15,000–40,000/year",
                f"Resident of {state}; {course}; income criteria apply",
                "Check state higher education portal",
                ["Domicile certificate", "Income certificate", "Mark sheets", f"ID from {uni}"],
                ctx,
                f"State scheme aligned with {city}, {state} and your course {course}.",
                "state",
                "state",
            )
        )

    # University-linked
    scholarships.append(
        _scholarship_template(
            f"Institutional aid — {uni}",
            uni,
            "Fee waiver / stipend (varies)",
            f"Enrolled students at {uni}; merit and need-based",
            "Contact scholarship cell — rolling",
            ["Application form", "Income affidavit", "Recommendation letter", "Mark sheets"],
            ctx,
            f"Direct match: you are a {course} student at {uni} in {city}.",
            "institutional",
            "institutional",
        )
    )

    for s in scholarships:
        enrich_scholarship_urls(s)
        missing = [d for d in s["documents"] if d]
        s["missing_documents"] = missing[:3]
        s["next_action"] = f"Obtain {missing[0] if missing else 'documents'} then apply via NSP or {s['provider']}"

    return {
        "scholarships": scholarships,
        "application_steps": [
            f"Confirm eligibility for {state} and central schemes",
            "Create/login on National Scholarship Portal (scholarships.gov.in)",
            f"Get documents attested by {uni} scholarship cell",
            "Submit before deadline and track status weekly",
        ],
        "tips": [
            f"Visit {uni} scholarship office in {city} for verified scheme list",
            "Apply early — state portals close without extension",
            f"Keep scanned PDFs under 200KB for NSP upload",
        ],
        "personalized_summary": (
            f"Found {len(scholarships)} schemes for {cat} student in {city}, {state} "
            f"studying {course} at {uni} (budget bracket: {income})."
        ),
    }


def generate_travel(ctx: UserContext) -> dict:
    """Weekend trip from student's city — location-aware recommendations."""
    city = ctx.city or "your city"
    budget = int(ctx.monthly_budget * 0.5) if ctx.monthly_budget else 6000
    budget = max(3000, min(budget, 25000))
    stay_budget = int(budget * 0.35)
    per_night = max(500, stay_budget // 2)

    from app.services.map_preview import coords_for_label, route_meta

    if "hyderabad" in city.lower():
        dest = "Ramoji Film City & Nagarjuna Sagar"
        d_lat, d_lon = 17.255, 78.680
        attractions = [
            {"name": "Ramoji Film City", "entry_fee_inr": 1350, "duration_hours": 6, "lat": 17.254, "lon": 78.680},
            {"name": "Nagarjuna Sagar Dam viewpoint", "entry_fee_inr": 20, "duration_hours": 3, "lat": 16.574, "lon": 79.312},
            {"name": "Sanghi Temple", "entry_fee_inr": 0, "duration_hours": 2, "lat": 17.350, "lon": 78.720},
        ]
        itinerary = [
            {
                "day": 1,
                "morning": "TSRTC from MGBS / Jubilee Bus Station → Ramoji Film City (~2h)",
                "afternoon": "Studio tour, live sets, lunch inside campus",
                "evening": "Check-in at budget stay near Abhyudaya Nagar",
            },
            {
                "day": 2,
                "morning": "Drive to Nagarjuna Sagar (~1.5h) — dam viewpoint",
                "afternoon": "Return to Hyderabad via Sagar Road",
                "evening": "Reach by 8 PM; metro from LB Nagar",
            },
        ]
        transport_hubs = [
            {"name": "Mahatma Gandhi Bus Station (MGBS)", "lat": 17.370, "lon": 78.480, "type": "bus"},
            {"name": "Secunderabad Railway Station", "lat": 17.440, "lon": 78.501, "type": "train"},
            {"name": "Rajiv Gandhi Intl Airport", "lat": 17.240, "lon": 78.429, "type": "airport"},
        ]
        transport_mode = "bus"
        fare_est = int(budget * 0.28)
    elif ctx.state == "Manipur":
        dest = "Loktak Lake"
        d_lat, d_lon = 24.558, 93.781
        attractions = [{"name": "Loktak Lake floating huts", "entry_fee_inr": 50, "duration_hours": 4}]
        itinerary = [
            {"day": 1, "morning": f"Cab from {city} to Loktak", "afternoon": "Boat ride", "evening": "Local homestay"},
            {"day": 2, "morning": "Keibul Lamjao National Park", "afternoon": f"Return to {city}", "evening": "—"},
        ]
        transport_hubs = [{"name": f"{city} ISBT", "lat": d_lat, "lon": d_lon, "type": "bus"}]
        transport_mode = "cab"
        fare_est = int(budget * 0.3)
    else:
        dest = f"Weekend getaway near {city}"
        dc = coords_for_label(dest) or coords_for_label(city) or (17.385, 78.486)
        d_lat, d_lon = dc
        attractions = [{"name": f"Heritage site near {dest}", "entry_fee_inr": 80, "duration_hours": 3}]
        itinerary = [
            {"day": 1, "morning": f"Depart {city}", "afternoon": "Sightseeing", "evening": "Rest"},
            {"day": 2, "morning": "Local explore", "afternoon": f"Return to {city}", "evening": "—"},
        ]
        transport_hubs = [{"name": f"{dest} bus stand", "lat": d_lat, "lon": d_lon, "type": "bus"}]
        transport_mode = "bus"
        fare_est = int(budget * 0.25)

    origin_coords = coords_for_label(city) or (17.385, 78.486)
    o_lat, o_lon = origin_coords
    origin = {"name": f"{city} (home)", "lat": o_lat, "lon": o_lon}
    trip_hub = {"name": dest, "lat": d_lat, "lon": d_lon}
    meta = route_meta(origin, trip_hub, transport_mode)

    return {
        "destination": dest,
        "origin_city": city,
        "origin": origin,
        "trip_hub": trip_hub,
        "transport_hubs": transport_hubs,
        "transport_mode": transport_mode,
        "days": 2,
        "budget_inr": budget,
        "fare_estimate_inr": fare_est,
        "safety_score": 8,
        "weather_hint": "Carry light rain jacket (monsoon season check)",
        "accommodation_type": "hostel",
        "route_meta": meta,
        "stays": [
            {
                "name": "Youth Hostel — trip center",
                "area": dest.split("&")[0].strip() if "&" in dest else dest,
                "price_per_night_inr": per_night,
                "lat": d_lat + 0.006,
                "lon": d_lon + 0.006,
            },
            {
                "name": "Budget Lodge — highway stop",
                "area": "NH65 corridor",
                "price_per_night_inr": max(400, per_night - 150),
                "lat": d_lat + 0.02,
                "lon": d_lon - 0.01,
            },
        ],
        "itinerary": itinerary,
        "budget_split": {
            "stay": stay_budget,
            "food": int(budget * 0.22),
            "transport": int(budget * 0.30),
            "activities": int(budget * 0.18),
        },
        "attractions": attractions,
        "tips": [
            "Book TSRTC / RedBus 48h ahead for student fare",
            "Carry college ID for ticket discounts",
            f"Target spend ≤ ₹{budget:,} including local autos",
        ],
    }


GENERATORS = {
    "finance": generate_finance,
    "housing": generate_housing,
    "career": generate_career,
    "academic": generate_academic,
    "government": generate_government,
    "travel": generate_travel,
}


def generate_for_agent(agent_key: str, ctx: UserContext) -> dict:
    fn = GENERATORS.get(agent_key)
    if not fn:
        return {}
    return fn(ctx)
