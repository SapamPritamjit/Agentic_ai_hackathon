"""
Route tool - generates Google Maps directions links between places.
No API key required.
"""

class RouteTool:

    def route_between(
        self,
        source_name: str,
        source_lat: float,
        source_lon: float,
        dest_name: str,
        dest_lat: float,
        dest_lon: float,
        mode: str = "walking",
    ) -> dict:
        """Google Maps route: source (hostel/hotel) → destination (campus/attraction)."""
        url = self.get_directions_url(source_lat, source_lon, dest_lat, dest_lon, mode)
        return {
            "source": {"name": source_name, "lat": source_lat, "lon": source_lon},
            "destination": {"name": dest_name, "lat": dest_lat, "lon": dest_lon},
            "distance_km": self._estimate_distance(source_lat, source_lon, dest_lat, dest_lon),
            "duration_text": f"~{max(5, int(self._estimate_distance(source_lat, source_lon, dest_lat, dest_lon) * 12))} min walk",
            "google_maps_url": url,
            "walking_route": self.get_directions_url(source_lat, source_lon, dest_lat, dest_lon, "walking"),
            "driving_route": self.get_directions_url(source_lat, source_lon, dest_lat, dest_lon, "driving"),
        }

    def get_directions_url(
        self,
        from_lat: float,
        from_lon: float,
        to_lat: float,
        to_lon: float,
        mode: str = "walking"
    ) -> str:
        """
        Generate Google Maps directions link.
        mode: driving, walking, bicycling, transit
        """
        base = f"https://www.google.com/maps/dir/{from_lat},{from_lon}/{to_lat},{to_lon}"
        
        # Mode codes: 0=driving, 1=bicycling, 2=walking, 3=transit
        mode_codes = {"driving": 0, "bicycling": 1, "walking": 2, "transit": 3}
        travel_mode = mode_codes.get(mode, 2)
        
        return f"{base}/data=!3m1!4b1!4m2!4m1!3e{travel_mode}"
    
    def get_route_text(
        self,
        from_name: str,
        to_name: str,
        from_lat: float,
        from_lon: float,
        to_lat: float,
        to_lon: float
    ) -> dict:
        """Get route info with multiple travel modes."""
        return {
            "from": from_name,
            "to": to_name,
            "walking": self.get_directions_url(from_lat, from_lon, to_lat, to_lon, "walking"),
            "driving": self.get_directions_url(from_lat, from_lon, to_lat, to_lon, "driving"),
            "transit": self.get_directions_url(from_lat, from_lon, to_lat, to_lon, "transit")
        }
    
    def get_routes_to_campus(
        self,
        campus_name: str,
        campus_lat: float,
        campus_lon: float,
        hostels: list[dict]
    ) -> list[dict]:
        """Generate routes from each hostel to campus."""
        routes = []
        for hostel in hostels[:5]:
            if hostel.get("lat") and hostel.get("lon"):
                hostel_name = hostel.get("short_name", hostel.get("name", "Unknown"))
                route = self.route_between(
                    hostel_name, hostel["lat"], hostel["lon"],
                    campus_name, campus_lat, campus_lon,
                )
                route.update({
                    "hostel": hostel_name,
                    "name": hostel_name,
                    "hostel_address": hostel.get("name", ""),
                })
                routes.append(route)
        routes.sort(key=lambda r: r["distance_km"])
        return routes
    
    def get_trip_routes(
        self,
        hotels: list[dict],
        attractions: list[dict]
    ) -> dict:
        """Generate routes between hotel and nearby attractions."""
        if not hotels or not attractions:
            return {"routes": []}
        
        hotel = hotels[0]
        routes = []
        for attr in attractions[:5]:
            if attr.get("lat") and attr.get("lon"):
                routes.append({
                    "from": hotel.get("short_name", hotel.get("name", "Hotel")),
                    "to": attr.get("title", "Attraction"),
                    "walking": self.get_directions_url(
                        hotel["lat"], hotel["lon"], attr["lat"], attr["lon"], "walking"
                    ),
                    "driving": self.get_directions_url(
                        hotel["lat"], hotel["lon"], attr["lat"], attr["lon"], "driving"
                    )
                })
        return {"hotel": hotel, "routes": routes}
    
    def _estimate_distance(self, lat1: float, lon1: float, lat2: float, lon2: float) -> float:
        """Haversine distance in km."""
        import math
        R = 6371
        dlat = math.radians(lat2 - lat1)
        dlon = math.radians(lon2 - lon1)
        a = (math.sin(dlat/2)**2 + 
             math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(dlon/2)**2)
        return round(R * 2 * math.atan2(math.sqrt(a), math.sqrt(1-a)), 1)


route_tool = RouteTool()