"""Folium maps for Housing and Travel — interactive Streamlit rendering."""

from __future__ import annotations

import math
from typing import Any, Optional

CITY_COORDS: dict[str, tuple[float, float]] = {
    "imphal": (24.8170, 93.9368),
    "manipur": (24.8170, 93.9368),
    "hyderabad": (17.3850, 78.4867),
    "bangalore": (12.9716, 77.5946),
    "bengaluru": (12.9716, 77.5946),
    "mumbai": (19.0760, 72.8777),
    "delhi": (28.6139, 77.2090),
    "goa": (15.2993, 74.1240),
    "loktak": (24.5580, 93.7810),
    "coorg": (12.3375, 75.8069),
    "lonavala": (18.7484, 73.4065),
    "chennai": (13.0827, 80.2707),
    "kolkata": (22.5726, 88.3639),
    "pune": (18.5204, 73.8567),
    "ramoji": (17.254, 78.680),
    "nagarjuna": (16.574, 79.312),
    "gachibowli": (17.440, 78.348),
    "warangal": (18.000, 79.588),
}


def coords_for_label(label: str) -> tuple[float, float] | None:
    if not label:
        return None
    lower = label.lower()
    for key, coords in CITY_COORDS.items():
        if key in lower:
            return coords
    return None


def _point(lat: Any, lon: Any) -> tuple[float, float] | None:
    if isinstance(lat, (int, float)) and isinstance(lon, (int, float)):
        return float(lat), float(lon)
    return None


def _resolve(point: dict | None, fallback_name: str = "") -> tuple[float, float] | None:
    if not point:
        return coords_for_label(fallback_name)
    coords = _point(point.get("lat"), point.get("lon"))
    if coords:
        return coords
    return coords_for_label(point.get("name", "") or fallback_name)


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6371
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = math.sin(dlat / 2) ** 2 + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(dlon / 2) ** 2
    return round(r * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a)), 1)


def _folium():
    try:
        import folium
        return folium
    except ImportError:
        return None


def build_route_map_html(source: Optional[dict], destination: Optional[dict], zoom: int = 13) -> str | None:
    m = build_route_map(source, destination, zoom)
    return m.get_root().render() if m else None


def build_route_map(source: Optional[dict], destination: Optional[dict], zoom: int = 13):
    folium = _folium()
    if not folium or not source or not destination:
        return None
    sp = _resolve(source)
    dp = _resolve(destination)
    if not sp or not dp:
        return None
    slat, slon = sp
    dlat, dlon = dp
    m = folium.Map(location=[(slat + dlat) / 2, (slon + dlon) / 2], zoom_start=zoom, tiles="OpenStreetMap")
    folium.Marker([slat, slon], popup=source.get("name", "Source"), icon=folium.Icon(color="green", icon="home")).add_to(m)
    folium.Marker([dlat, dlon], popup=destination.get("name", "Campus"), icon=folium.Icon(color="red", icon="education")).add_to(m)
    folium.PolyLine([[slat, slon], [dlat, dlon]], color="#a78bfa", weight=4, opacity=0.85).add_to(m)
    folium.Circle([dlat, dlon], radius=800, color="#34d399", fill=True, fill_opacity=0.08).add_to(m)
    return m


def build_housing_map(
    destination: dict,
    listings: list[dict],
    transport: list[dict] | None = None,
    zoom: int = 14,
):
    folium = _folium()
    if not folium:
        return None
    campus = _resolve(destination, destination.get("name", "Campus"))
    if not campus:
        return None
    clat, clon = campus
    m = folium.Map(location=[clat, clon], zoom_start=zoom, tiles="OpenStreetMap")
    folium.Marker(
        [clat, clon],
        popup=destination.get("name", "University"),
        tooltip="Campus",
        icon=folium.Icon(color="red", icon="education"),
    ).add_to(m)
    folium.Circle([clat, clon], radius=1200, color="#34d399", fill=True, fill_opacity=0.06, popup="Safety radius ~1.2km").add_to(m)

    for i, item in enumerate(listings or []):
        coords = _resolve(item, item.get("area", ""))
        if not coords:
            # offset around campus for demo visibility
            coords = (clat + 0.008 * (i + 1), clon + 0.006 * (i + 1))
        lat, lon = coords
        dist = haversine_km(lat, lon, clat, clon)
        walk_min = max(5, int(dist * 12))
        folium.Marker(
            [lat, lon],
            popup=f"{item.get('name', 'Stay')} · {dist}km · ~{walk_min} min walk",
            tooltip=item.get("name", "PG/Hostel"),
            icon=folium.Icon(color="green", icon="home"),
        ).add_to(m)
        folium.PolyLine([[lat, lon], [clat, clon]], color="#6d28d9", weight=2, opacity=0.5, dash_array="6").add_to(m)

    for hub in (transport or []):
        hc = _resolve(hub, hub.get("name", ""))
        if hc:
            folium.Marker(
                hc,
                popup=hub.get("name", "Transport"),
                icon=folium.Icon(color="orange", icon="info-sign"),
            ).add_to(m)

    return m


def build_travel_map(
    origin: Optional[dict],
    destination: Optional[dict],
    stays: list[dict] | None = None,
    transport_hubs: list[dict] | None = None,
    attractions: list[dict] | None = None,
    zoom: int = 11,
):
    folium = _folium()
    if not folium:
        return None

    markers: list[tuple[float, float, str, str, str]] = []

    def add(point: dict | None, color: str, icon: str, label: str) -> None:
        c = _resolve(point, point.get("name", "") if point else "")
        if c:
            markers.append((c[0], c[1], (point or {}).get("name", label), color, icon))

    add(origin, "blue", "plane", "Start")
    add(destination, "red", "flag", "Destination")
    for hub in transport_hubs or []:
        add(hub, "orange", "info-sign", "Transport")
    for stay in stays or []:
        add(stay, "green", "bed", "Stay")
    for att in attractions or []:
        add(att, "purple", "star", "Attraction")

    if len(markers) < 1 and destination:
        c = _resolve(destination, destination.get("name", ""))
        if c:
            markers.append((c[0], c[1], destination.get("name", "Destination"), "red", "flag"))

    if not markers:
        return None

    lats = [x[0] for x in markers]
    lons = [x[1] for x in markers]
    m = folium.Map(location=[sum(lats) / len(lats), sum(lons) / len(lons)], zoom_start=zoom, tiles="OpenStreetMap")

    route: list[list[float]] = []
    for lat, lon, name, color, icon in markers:
        folium.Marker([lat, lon], popup=name, tooltip=name, icon=folium.Icon(color=color, icon=icon)).add_to(m)
        route.append([lat, lon])
    if len(route) >= 2:
        folium.PolyLine(route, color="#a78bfa", weight=4, opacity=0.8, dash_array="8").add_to(m)

    return m


def build_travel_map_html(
    origin: Optional[dict],
    destination: Optional[dict],
    stays: list[dict] | None = None,
    transport_hubs: list[dict] | None = None,
    zoom: int = 12,
) -> str | None:
    m = build_travel_map(origin, destination, stays, transport_hubs)
    return m.get_root().render() if m else None


def route_meta(origin: dict, destination: dict, mode: str = "bus") -> dict:
    o = _resolve(origin, origin.get("name", ""))
    d = _resolve(destination, destination.get("name", ""))
    if not o or not d:
        return {}
    dist = haversine_km(o[0], o[1], d[0], d[1])
    speed = {"walking": 5, "bus": 25, "train": 45, "flight": 400}.get(mode, 30)
    hours = dist / speed
    if hours < 1:
        eta = f"~{max(15, int(hours * 60))} min"
    else:
        eta = f"~{hours:.1f} h"
    return {
        "distance_km": dist,
        "eta_text": eta,
        "transport_mode": mode.title(),
        "google_maps_url": f"https://www.google.com/maps/dir/{o[0]},{o[1]}/{d[0]},{d[1]}",
    }
