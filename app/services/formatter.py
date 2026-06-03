"""Normalize strict JSON agent outputs for Streamlit."""

import re
import time
from typing import Any

from app.core.logging_config import logger
from app.services.map_preview import build_housing_map, build_route_map_html, build_travel_map_html, route_meta


def _agent_data(results: dict, key: str) -> dict:
    block = results.get(key) or {}
    if block.get("data") and isinstance(block["data"], dict):
        return block["data"]
    return block if isinstance(block, dict) else {}


def _numeric_budget(value: Any) -> dict[str, float]:
    if not isinstance(value, dict):
        return {}
    out: dict[str, float] = {}
    for k, v in value.items():
        if k in ("total", "verdict", "city", "extracted", "_fallback", "_error"):
            continue
        if isinstance(v, (int, float)):
            out[str(k)] = float(v)
    return out


def _enrich_route(item: dict, default_dest: dict | None = None) -> dict:
    route = item.get("route") or {}
    if route.get("google_maps_url"):
        item["view_route_url"] = route["google_maps_url"]
        item["route_source"] = route.get("source")
        item["route_destination"] = route.get("destination")
        item["map_preview_html"] = build_route_map_html(
            route.get("source"), route.get("destination")
        )
        return item

    slat, slon = item.get("lat"), item.get("lon")
    dest = default_dest or {}
    dlat, dlon = dest.get("lat"), dest.get("lon")
    if all(isinstance(x, (int, float)) for x in (slat, slon, dlat, dlon)):
        from app.tools.route_tool import route_tool
        route = route_tool.route_between(
            item.get("name", "Stay"), slat, slon,
            dest.get("name", "Campus"), dlat, dlon,
        )
        item["route"] = route
        item["view_route_url"] = route.get("google_maps_url")
        item["route_source"] = route.get("source")
        item["route_destination"] = route.get("destination")
        item["map_preview_html"] = build_route_map_html(
            route.get("source"), route.get("destination")
        )
    return item


def _enrich_travel(travel: dict) -> dict:
    """Attach routes, map preview, and map CTAs for the Travel module."""
    from app.services.map_preview import build_travel_map_html, coords_for_label

    if not travel:
        return travel

    dest_name = travel.get("destination") or "Destination"
    origin = travel.get("origin") or {}
    if not origin.get("name"):
        origin = {"name": travel.get("origin_city") or "Home", "lat": origin.get("lat"), "lon": origin.get("lon")}

    trip_hub = travel.get("trip_hub") or {"name": dest_name, "lat": None, "lon": None}
    hub_coords = coords_for_label(str(dest_name))
    if hub_coords and not trip_hub.get("lat"):
        trip_hub = {**trip_hub, "lat": hub_coords[0], "lon": hub_coords[1]}

    if not origin.get("lat"):
        o_coords = coords_for_label(str(origin.get("name", "")))
        if o_coords:
            origin = {**origin, "lat": o_coords[0], "lon": o_coords[1]}

    stays = []
    for s in travel.get("stays", []) or []:
        stay = _enrich_route(dict(s), trip_hub)
        stays.append(stay)
    travel["stays"] = stays

    hubs = travel.get("transport_hubs") or []
    if not hubs and trip_hub.get("lat"):
        lat, lon = trip_hub["lat"], trip_hub["lon"]
        hubs = [
            {"name": f"{dest_name} bus stand", "lat": lat, "lon": lon, "type": "bus"},
            {"name": f"{dest_name} railway station", "lat": lat + 0.012, "lon": lon + 0.008, "type": "train"},
            {"name": f"Nearest airport (regional)", "lat": lat + 0.05, "lon": lon + 0.05, "type": "airport"},
        ]
    travel["transport_hubs"] = hubs
    travel["trip_hub"] = trip_hub
    travel["origin"] = origin

    travel["map_preview_html"] = build_travel_map_html(origin, trip_hub, stays, hubs)
    travel["route_meta"] = route_meta(origin, trip_hub, travel.get("transport_mode", "bus"))
    if not travel.get("safety_score"):
        travel["safety_score"] = 7
    if not travel.get("weather_hint"):
        travel["weather_hint"] = "Check forecast 48h before departure"
    if not travel.get("fare_estimate_inr") and travel.get("budget_inr"):
        travel["fare_estimate_inr"] = int(travel["budget_inr"] * 0.25)

    if trip_hub.get("lat") and trip_hub.get("lon"):
        lat, lon = trip_hub["lat"], trip_hub["lon"]
        travel["google_maps_url"] = f"https://www.google.com/maps/search/?api=1&query={lat},{lon}"
        travel["nearby_hostels_url"] = f"https://www.google.com/maps/search/hostels/@{lat},{lon},13z"
        if origin.get("lat") and origin.get("lon"):
            travel["view_route_url"] = (
                f"https://www.google.com/maps/dir/{origin['lat']},{origin['lon']}/"
                f"{lat},{lon}"
            )
    elif stays and stays[0].get("view_route_url"):
        travel["view_route_url"] = stays[0]["view_route_url"]

    return travel


def build_formatted_memory(
    user_input: str,
    executed: set[str],
    results: dict,
    calendar_event_count: int,
    agent_status: dict | None = None,
) -> dict:
    finance_d = _agent_data(results, "finance")
    housing_d = _agent_data(results, "housing")
    career_d = _agent_data(results, "career")
    academic_d = _agent_data(results, "academic")
    government_d = _agent_data(results, "government")
    travel_d = _agent_data(results, "travel")

    budget = _numeric_budget(finance_d.get("breakdown") or finance_d.get("budget_breakdown"))
    if not budget and finance_d.get("monthly_budget_inr"):
        total = float(finance_d["monthly_budget_inr"])
        budget = {
            "rent": round(total * 0.5),
            "food": round(total * 0.25),
            "transport": round(total * 0.1),
            "study": round(total * 0.05),
            "savings": round(total * 0.1),
        }
    if not budget:
        m = re.search(r"₹?\s*(\d{1,3}(?:,\d{3})*|\d+)", user_input)
        if m:
            t = int(m.group(1).replace(",", ""))
            budget = {"rent": int(t * 0.5), "food": int(t * 0.25), "transport": int(t * 0.1), "savings": int(t * 0.15)}

    dest = housing_d.get("destination") or {}
    listings = [_enrich_route(dict(x), dest) for x in housing_d.get("listings", [])]
    housing_map = build_housing_map(dest, listings)
    transport_hubs = housing_d.get("transport_hubs") or []
    if not transport_hubs and dest.get("lat"):
        transport_hubs = [
            {"name": "Bus stand", "lat": dest["lat"], "lon": (dest.get("lon") or 0) + 0.01},
            {"name": "Metro / city bus", "lat": dest["lat"], "lon": (dest.get("lon") or 0) - 0.01},
        ]

    internships = career_d.get("internships") or []
    from app.services.scholarship_links import enrich_scholarship_urls
    scholarships = [
        enrich_scholarship_urls(s)
        for s in (government_d.get("scholarships") or [])
        if isinstance(s, dict)
    ]

    travel_enriched = _enrich_travel(dict(travel_d))

    payload = {
        "input": user_input,
        "agents": sorted(executed),
        "agent_status": agent_status or {},
        "timestamp": time.time(),
        "housing": {
            "destination": dest,
            "accommodation_type": housing_d.get("accommodation_type"),
            "area_overview": housing_d.get("area_overview", ""),
            "listings": listings,
            "commute_tips": housing_d.get("commute_tips", []),
            "booking_checklist": housing_d.get("booking_checklist", []),
            "transport_hubs": transport_hubs,
            "has_map": housing_map is not None,
        },
        "career": career_d,
        "academic": academic_d,
        "government": government_d,
        "finance": finance_d,
        "travel": travel_enriched,
        "internships": internships,
        "scholarships": scholarships,
        "budget": budget,
        "calendar_events": calendar_event_count,
    }
    logger.info("Formatted JSON | listings=%s internships=%s", len(listings), len(internships))
    return payload


def empty_formatted_response() -> dict:
    return {
        "input": "",
        "agents": [],
        "agent_status": {},
        "housing": {"destination": {}, "listings": [], "commute_tips": [], "booking_checklist": []},
        "career": {"internships": [], "skill_roadmap_weeks": []},
        "academic": {"weeks": [], "tips": []},
        "government": {"scholarships": [], "application_steps": []},
        "finance": {"breakdown": {}, "savings_tips": []},
        "travel": {"stays": [], "itinerary": []},
        "internships": [],
        "scholarships": [],
        "budget": {},
        "calendar_events": 0,
    }
