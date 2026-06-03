from app.agents.base import BaseAgent
from app.core.schemas import HOUSING_JSON_SCHEMA, JSON_RULES
from app.core.user_context import resolve_user_context
from app.memory.memory import memory
from app.services.retrieval_layer import get_retrieval_layer
from app.tools.place_tool import place_tool
from app.tools.route_tool import route_tool

HOUSING_SYSTEM = f"""You are CampusOS Housing Agent. {JSON_RULES}
Schema: {HOUSING_JSON_SCHEMA}
MUST use CAMPUSOS USER CONTEXT city and university. Never recommend another city.
Use listing names/distances from TOOL DATA. Do not invent coordinates."""


class HousingAgent(BaseAgent):
    def __init__(self):
        self.name = "HousingAgent"
        self.agent_key = "housing"

    def _resolve_destination(self, ctx, user_input: str) -> str:
        if ctx.university and ctx.city:
            return f"{ctx.university}, {ctx.city}"
        if ctx.university:
            return ctx.university
        if ctx.city:
            return ctx.city
        from app.core.user_context import _extract_city_from_text
        extracted = _extract_city_from_text(user_input)
        return extracted or ""

    async def _act_with_model(self, user_id: str, user_input: str, model_config) -> dict:
        """Act method with model config for runtime routing."""
        ctx = self.get_ctx(user_id)

        user_lower = user_input.lower()
        acc_type = "hostel"
        if any(k in user_lower for k in ("pg", "paying guest")):
            acc_type = "PG"
        elif any(k in user_lower for k in ("flat", "apartment", "rent")):
            acc_type = "apartment"

        dest_label = self._resolve_destination(ctx, user_input)
        if not dest_label:
            return self.fail("City or university required in profile", self.contextual_default(user_id))

        # Use retrieval layer for housing
        retrieval = get_retrieval_layer()
        retrieval_listings = await retrieval.fetch("housing", f"{acc_type} near {dest_label}", filters={"city": ctx.city})

        college = await place_tool.geocode(dest_label)
        amenity = "hostel" if acc_type == "hostel" else ("guest_house" if acc_type == "PG" else "apartment")

        osm_places = []
        routes = []
        if college and college.get("lat"):
            osm_places = await place_tool.find_nearby(
                college["lat"], college["lon"], amenity=amenity, radius_m=5000, limit=8
            )
            routes = route_tool.get_routes_to_campus(
                dest_label, college["lat"], college["lon"], osm_places
            )

        tool_listings = []
        dest_point = {
            "name": college.get("name", dest_label) if college else dest_label,
            "lat": college.get("lat") if college else None,
            "lon": college.get("lon") if college else None,
        }

        route_by_name = {r.get("hostel", "").lower(): r for r in routes}
        for place, route in zip(osm_places[:5], routes[:5]):
            name = place.get("short_name") or place.get("name", "Stay")
            tool_listings.append({
                "name": name,
                "type": acc_type,
                "area": place.get("name", "Nearby")[:80],
                "rent_inr": "Check locally",
                "distance_km": route.get("distance_km", 0),
                "lat": place.get("lat"),
                "lon": place.get("lon"),
                "safety_tip": "Visit before booking",
                "route": route,
            })

        default = self.contextual_default(user_id)
        default["destination"] = dest_point
        default["accommodation_type"] = acc_type
        
        # Combine retrieval listings with tool listings
        if retrieval_listings:
            default["listings"] = retrieval_listings
        elif tool_listings:
            default["listings"] = tool_listings

        prompt = (
            f"CAMPUSOS USER CONTEXT:\n{ctx.to_prompt_block()}\n\n"
            f"Request: {user_input[:1200]}\n"
            f"TOOL DATA listings (keep names/distances): {tool_listings}\n"
            f"Destination: {dest_point}\n"
            f"Budget ₹{int(ctx.monthly_budget)} — rent should fit finance constraints.\n"
            "Fill area_overview, commute_tips, booking_checklist for THIS city only."
        )
        data = await self.think_json(prompt, HOUSING_SYSTEM, default, max_tokens=650, model_id=model_config.model_id)

        if isinstance(data, dict):
            listings = data.get("listings") or tool_listings
            for item in listings:
                if not item.get("route") and item.get("lat") and dest_point.get("lat"):
                    item["route"] = route_tool.route_between(
                        item.get("name", "Stay"), item["lat"], item["lon"],
                        dest_point["name"], dest_point["lat"], dest_point["lon"],
                    )
                elif not item.get("route"):
                    key = (item.get("name") or "").lower()
                    if key in route_by_name:
                        item["route"] = route_by_name[key]
            data["destination"] = dest_point
            data["listings"] = listings

        memory.log_interaction(user_id, self.name, user_input, str(data)[:400])
        return self.ok(data, [
            "accommodation_detected",
            f"{len(tool_listings)}_map_listings",
            f"{len(routes)}_routes",
        ])

    async def _act_default(self, user_id: str, user_input: str) -> dict:
        """Default act method for backward compatibility."""
        ctx = self.get_ctx(user_id)
        if self._is_demo():
            return self.ok(self.contextual_default(user_id), ["contextual_housing"])

        user_lower = user_input.lower()
        acc_type = "hostel"
        if any(k in user_lower for k in ("pg", "paying guest")):
            acc_type = "PG"
        elif any(k in user_lower for k in ("flat", "apartment", "rent")):
            acc_type = "apartment"

        dest_label = self._resolve_destination(ctx, user_input)
        if not dest_label:
            return self.fail("City or university required in profile", self.contextual_default(user_id))

        # Use retrieval layer for housing
        retrieval = get_retrieval_layer()
        retrieval_listings = await retrieval.fetch("housing", f"{acc_type} near {dest_label}", filters={"city": ctx.city})

        college = await place_tool.geocode(dest_label)
        amenity = "hostel" if acc_type == "hostel" else ("guest_house" if acc_type == "PG" else "apartment")

        osm_places = []
        routes = []
        if college and college.get("lat"):
            osm_places = await place_tool.find_nearby(
                college["lat"], college["lon"], amenity=amenity, radius_m=5000, limit=8
            )
            routes = route_tool.get_routes_to_campus(
                dest_label, college["lat"], college["lon"], osm_places
            )

        tool_listings = []
        dest_point = {
            "name": college.get("name", dest_label) if college else dest_label,
            "lat": college.get("lat") if college else None,
            "lon": college.get("lon") if college else None,
        }

        route_by_name = {r.get("hostel", "").lower(): r for r in routes}
        for place, route in zip(osm_places[:5], routes[:5]):
            name = place.get("short_name") or place.get("name", "Stay")
            tool_listings.append({
                "name": name,
                "type": acc_type,
                "area": place.get("name", "Nearby")[:80],
                "rent_inr": "Check locally",
                "distance_km": route.get("distance_km", 0),
                "lat": place.get("lat"),
                "lon": place.get("lon"),
                "safety_tip": "Visit before booking",
                "route": route,
            })

        default = self.contextual_default(user_id)
        default["destination"] = dest_point
        default["accommodation_type"] = acc_type
        
        # Combine retrieval listings with tool listings
        if retrieval_listings:
            default["listings"] = retrieval_listings
        elif tool_listings:
            default["listings"] = tool_listings

        prompt = (
            f"CAMPUSOS USER CONTEXT:\n{ctx.to_prompt_block()}\n\n"
            f"Request: {user_input[:1200]}\n"
            f"TOOL DATA listings (keep names/distances): {tool_listings}\n"
            f"RETRIEVED: {retrieval_listings}\n"
            f"Destination: {dest_point}\n"
            f"Budget ₹{int(ctx.monthly_budget)} — rent should fit finance constraints.\n"
            "Fill area_overview, commute_tips, booking_checklist for THIS city only."
        )
        data = await self.think_json(prompt, HOUSING_SYSTEM, default, max_tokens=650)

        if isinstance(data, dict):
            listings = data.get("listings") or (retrieval_listings or tool_listings)
            for item in listings:
                if not item.get("route") and item.get("lat") and dest_point.get("lat"):
                    item["route"] = route_tool.route_between(
                        item.get("name", "Stay"), item["lat"], item["lon"],
                        dest_point["name"], dest_point["lat"], dest_point["lon"],
                    )
                elif not item.get("route"):
                    key = (item.get("name") or "").lower()
                    if key in route_by_name:
                        item["route"] = route_by_name[key]
            data["destination"] = dest_point
            data["listings"] = listings

        memory.log_interaction(user_id, self.name, user_input, str(data)[:400])
        return self.ok(data, [
            "accommodation_detected",
            f"{len(tool_listings)}_map_listings",
            f"{len(routes)}_routes",
        ])
