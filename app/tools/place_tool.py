"""
Place search tool using free OpenStreetMap APIs (Nominatim).
No API key required. Rate limited to 1 request/second.
"""

import httpx
import asyncio
import time

class PlaceSearchTool:
    NOMINATIM_URL = "https://nominatim.openstreetmap.org"
    USER_AGENT = "CampusOS-Hackathon/1.0 (student-project)"

    def __init__(self):
        self.last_request_time = 0

    def get_static_map_url(
        self,
        lat: float,
        lon: float,
        zoom: int = 12,
        width: int = 600,
        height: int = 400,
        marker_lat: float = None,
        marker_lon: float = None
    ) -> str:
        """Generate a Google Maps link."""
        if marker_lat and marker_lon:
            return f"https://www.google.com/maps?q={marker_lat},{marker_lon}&z={zoom}"
        return f"https://www.google.com/maps/@{lat},{lon},{zoom}z"

    def get_map_urls_for_places(
        self,
        center_lat: float,
        center_lon: float,
        places: list[dict],
        zoom: int = 12
    ) -> dict:
        """Generate Google Maps links for destination and nearby places."""
        maps = {
            "overview": self.get_static_map_url(center_lat, center_lon, zoom - 1),
            "detailed": self.get_static_map_url(center_lat, center_lon, zoom + 1, marker_lat=center_lat, marker_lon=center_lon),
            "places": []
        }
        for place in places[:5]:
            if place.get("lat") and place.get("lon"):
                maps["places"].append({
                    "name": place.get("short_name", place.get("name", "Unknown")),
                    "google_maps": f"https://www.google.com/maps?q={place['lat']},{place['lon']}&z={zoom+2}",
                    "lat": place["lat"],
                    "lon": place["lon"]
                })
        return maps

    async def _nominatim_get(self, endpoint: str, params: dict) -> dict:
        now = time.time()
        if now - self.last_request_time < 1.1:
            await asyncio.sleep(1.1 - (now - self.last_request_time))
        self.last_request_time = time.time()
        async with httpx.AsyncClient(timeout=15.0) as client:
            response = await client.get(
                f"{self.NOMINATIM_URL}/{endpoint}",
                params=params,
                headers={"User-Agent": self.USER_AGENT}
            )
            return response.json()

    async def geocode(self, place_name: str) -> dict:
        try:
            results = await self._nominatim_get("search", {
                "q": f"{place_name}, India",
                "format": "json",
                "limit": 1,
                "countrycodes": "in"
            })
            if results:
                return {
                    "name": results[0].get("display_name"),
                    "lat": float(results[0].get("lat", 0)),
                    "lon": float(results[0].get("lon", 0))
                }
            return None
        except Exception as e:
            print(f"  [PlaceTool] Geocode error: {e}")
            return None

    async def find_nearby(self, lat: float, lon: float, amenity: str = "hotel", radius_m: int = 5000, limit: int = 15) -> list:
        radius_deg = min(radius_m / 111000.0, 0.05)
        viewbox = f"{lon - radius_deg},{lat - radius_deg},{lon + radius_deg},{lat + radius_deg}"
        try:
            results = await self._nominatim_get("search", {
                "q": f"[{amenity}]", "format": "json", "limit": limit,
                "viewbox": viewbox, "bounded": 1, "addressdetails": 1
            })
            return [{
                "name": r.get("display_name", ""),
                "short_name": r.get("name", ""),
                "lat": float(r.get("lat", 0)),
                "lon": float(r.get("lon", 0)),
                "type": r.get("type"),
                "address": r.get("address", {})
            } for r in results]
        except Exception as e:
            print(f"  [PlaceTool] Nearby error: {e}")
            return []

    async def find_hotels_for_travel(self, destination: str, limit: int = 15) -> dict:
        location = await self.geocode(destination)
        if not location:
            return {"location": None, "hotels": [], "error": f"Could not find '{destination}'"}
        hotels = await self.find_nearby(location["lat"], location["lon"], "hotel", 5000, limit)
        return {"location": location, "hotels": hotels, "total_found": len(hotels)}

    async def find_hostels_near_college(self, college_name: str, max_results: int = 10) -> dict:
        college = await self.geocode(college_name)
        if not college:
            return {"college": None, "hostels": [], "error": f"Could not find '{college_name}'"}
        hostels = await self.find_nearby(college["lat"], college["lon"], "hostel", 3000, max_results)
        return {"college": college, "hostels": hostels, "total_found": len(hostels)}


place_tool = PlaceSearchTool()