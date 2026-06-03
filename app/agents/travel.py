import asyncio

from app.agents.base import BaseAgent
from app.core.schemas import JSON_RULES, TRAVEL_JSON_SCHEMA
from app.memory.memory import memory
from app.services.retrieval_layer import get_retrieval_layer
from app.tools.place_tool import place_tool
from app.tools.route_tool import route_tool

TRAVEL_SYSTEM = f"""You are CampusOS Travel Agent for students. {JSON_RULES}
Schema: {TRAVEL_JSON_SCHEMA}
Trips should start from student's city in USER CONTEXT unless user names another destination."""


class TravelAgent(BaseAgent):
    def __init__(self):
        self.name = "TravelAgent"
        self.agent_key = "travel"

    async def _act_with_model(self, user_id: str, user_input: str, model_config) -> dict:
        """Act method with model config for runtime routing."""
        ctx = self.get_ctx(user_id)

        context = memory.get_context_for_agent(user_id)
        default = self.contextual_default(user_id)

        params = await self.think_json(
            f"CAMPUSOS USER CONTEXT:\n{ctx.to_prompt_block()}\nExtract trip JSON: {user_input[:800]}",
            '{"destination": string, "days": number, "budget_inr": number, "accommodation_type": string}',
            {
                "destination": default.get("destination", ctx.city),
                "days": default.get("days", 2),
                "budget_inr": int(ctx.monthly_budget * 0.4) if ctx.monthly_budget else default.get("budget_inr", 6000),
                "accommodation_type": "hostel",
            },
            max_tokens=120,
            model_id=model_config.model_id,
        )
        dest = params.get("destination", ctx.city) if isinstance(params, dict) else ctx.city
        days = int(params.get("days", 2)) if isinstance(params, dict) else 2
        budget = int(params.get("budget_inr", default.get("budget_inr", 6000))) if isinstance(params, dict) else 6000
        acc = params.get("accommodation_type", "hostel") if isinstance(params, dict) else "hostel"

        # Use retrieval layer for travel data
        retrieval = get_retrieval_layer()
        retrieval_travel = await retrieval.fetch("travel", f"travel to {dest}", filters={"destination": dest})

        hotel_data = await place_tool.find_hotels_for_travel(dest, limit=8)
        hotels = hotel_data.get("hotels", [])[:5]
        location = hotel_data.get("location") or {}

        stays = []
        hub = {"name": f"{dest} center", "lat": location.get("lat"), "lon": location.get("lon")}
        for h in hotels[:3]:
            stay = {
                "name": h.get("short_name") or h.get("name", "Stay"),
                "area": dest,
                "price_per_night_inr": max(400, budget // max(days, 1) // 2),
                "lat": h.get("lat"),
                "lon": h.get("lon"),
            }
            if stay["lat"] and hub.get("lat"):
                stay["route"] = route_tool.route_between(
                    stay["name"], stay["lat"], stay["lon"],
                    hub["name"], hub["lat"], hub["lon"],
                )
            stays.append(stay)

        tool_default = {**default, "destination": dest, "days": days, "budget_inr": budget, "accommodation_type": acc}
        if stays:
            tool_default["stays"] = stays
        if retrieval_travel:
            tool_default["travel_options"] = retrieval_travel

        prompt = (
            f"{context}\nCAMPUSOS USER CONTEXT:\n{ctx.to_prompt_block()}\n"
            f"Request: {user_input[:1000]}\n"
            f"From: {ctx.city} | Dest: {dest} | Days: {days} | Budget: ₹{budget}\n"
            f"STAYS: {stays}\nRETRIEVED TRAVEL: {retrieval_travel}\n"
            "Build itinerary within budget."
        )
        data = await self.think_json(prompt, TRAVEL_SYSTEM, tool_default, max_tokens=750, model_id=model_config.model_id)

        memory.log_interaction(user_id, self.name, user_input, str(data)[:400])
        return self.ok(data, ["trip_planned", f"{len(data.get('stays', []))}_stays", "routes_generated"])

    async def _act_default(self, user_id: str, user_input: str) -> dict:
        """Default act method for backward compatibility."""
        ctx = self.get_ctx(user_id)
        if self._is_demo():
            return self.ok(self.contextual_default(user_id), ["contextual_travel"])

        context = memory.get_context_for_agent(user_id)
        default = self.contextual_default(user_id)

        params = await self.think_json(
            f"CAMPUSOS USER CONTEXT:\n{ctx.to_prompt_block()}\nExtract trip JSON: {user_input[:800]}",
            '{"destination": string, "days": number, "budget_inr": number, "accommodation_type": string}',
            {
                "destination": default.get("destination", ctx.city),
                "days": default.get("days", 2),
                "budget_inr": int(ctx.monthly_budget * 0.4) if ctx.monthly_budget else default.get("budget_inr", 6000),
                "accommodation_type": "hostel",
            },
            max_tokens=120,
        )
        dest = params.get("destination", ctx.city) if isinstance(params, dict) else ctx.city
        days = int(params.get("days", 2)) if isinstance(params, dict) else 2
        budget = int(params.get("budget_inr", default.get("budget_inr", 6000))) if isinstance(params, dict) else 6000
        acc = params.get("accommodation_type", "hostel") if isinstance(params, dict) else "hostel"

        # Use retrieval layer for travel data
        retrieval = get_retrieval_layer()
        retrieval_travel = await retrieval.fetch("travel", f"travel to {dest}", filters={"destination": dest})

        hotel_data = await place_tool.find_hotels_for_travel(dest, limit=8)
        hotels = hotel_data.get("hotels", [])[:5]
        location = hotel_data.get("location") or {}

        stays = []
        hub = {"name": f"{dest} center", "lat": location.get("lat"), "lon": location.get("lon")}
        for h in hotels[:3]:
            stay = {
                "name": h.get("short_name") or h.get("name", "Stay"),
                "area": dest,
                "price_per_night_inr": max(400, budget // max(days, 1) // 2),
                "lat": h.get("lat"),
                "lon": h.get("lon"),
            }
            if stay["lat"] and hub.get("lat"):
                stay["route"] = route_tool.route_between(
                    stay["name"], stay["lat"], stay["lon"],
                    hub["name"], hub["lat"], hub["lon"],
                )
            stays.append(stay)

        tool_default = {**default, "destination": dest, "days": days, "budget_inr": budget, "accommodation_type": acc}
        if stays:
            tool_default["stays"] = stays
        if retrieval_travel:
            tool_default["travel_options"] = retrieval_travel

        prompt = (
            f"{context}\nCAMPUSOS USER CONTEXT:\n{ctx.to_prompt_block()}\n"
            f"Request: {user_input[:1000]}\n"
            f"From: {ctx.city} | Dest: {dest} | Days: {days} | Budget: ₹{budget}\n"
            f"STAYS: {stays}\nRETRIEVED TRAVEL: {retrieval_travel}\n"
            "Build itinerary within budget."
        )
        data = await self.think_json(prompt, TRAVEL_SYSTEM, tool_default, max_tokens=750)

        memory.log_interaction(user_id, self.name, user_input, str(data)[:400])
        return self.ok(data, ["trip_planned", f"{len(data.get('stays', []))}_stays", "routes_generated"])
