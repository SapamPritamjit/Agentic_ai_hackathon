from app.agents.base import BaseAgent
from app.core.schemas import CAREER_JSON_SCHEMA, JSON_RULES
from app.memory.memory import memory
from app.services.retrieval_layer import get_retrieval_layer

CAREER_SYSTEM = f"""You are CampusOS Career Agent. {JSON_RULES}
Schema: {CAREER_JSON_SCHEMA}
Internships MUST be in the student's city from USER CONTEXT unless user asks remote."""


class CareerAgent(BaseAgent):
    def __init__(self):
        self.name = "CareerAgent"
        self.agent_key = "career"

    async def _act_with_model(self, user_id: str, user_input: str, model_config) -> dict:
        """Act method with model config for runtime routing."""
        ctx = self.get_ctx(user_id)

        context = memory.get_context_for_agent(user_id)
        default = self.contextual_default(user_id)
        location = ctx.city or default.get("location", "")

        # Get adaptive recommendation based on user preferences
        adaptive_rec = self._get_adaptive_recommendation(
            user_id,
            "career_internship",
            {"course": ctx.course, "city": ctx.city}
        )

        params = await self.think_json(
            f"CAMPUSOS USER CONTEXT:\n{ctx.to_prompt_block()}\nExtract role JSON from: {user_input[:800]}",
            '{"role": string, "location": string}',
            {"role": default.get("role", "intern"), "location": location},
            max_tokens=120,
            model_id=model_config.model_id,
        )
        role = params.get("role", default.get("role")) if isinstance(params, dict) else default.get("role")
        location = params.get("location", location) if isinstance(params, dict) else location
        if ctx.city and location.lower() not in ctx.city.lower():
            location = ctx.city

        # Track user preferences
        self._track_preference(user_id, "preferred_role", role, confidence=0.8)
        self._track_preference(user_id, "preferred_location", location, confidence=0.9)

        # Use retrieval layer for internships
        retrieval = get_retrieval_layer()
        listings = await retrieval.fetch("internships", f"{role} internship", filters={"city": location})

        prompt = (
            f"{context}\nRequest: {user_input[:1200]}\n"
            f"Role: {role} | City: {location} | Course: {ctx.course}\n"
            f"RETRIEVED: {listings}\n"
            f"ADAPTIVE RECOMMENDATION: {adaptive_rec}\n"
            "Return 3-4 internships as JSON for THIS city using retrieved data."
        )
        data = await self.think_json(prompt, CAREER_SYSTEM, default, max_tokens=750, model_id=model_config.model_id)
        memory.log_interaction(user_id, self.name, user_input, str(data)[:400])

        # Track interaction pattern
        self._track_interaction_pattern(
            user_id,
            "career_search",
            {"role": role, "location": location, "course": ctx.course},
            "success" if data.get("internships") else "no_results"
        )

        return self.ok(
            data,
            ["requirements_extracted", f"{len(data.get('internships', []))}_internships", "roadmap_created"],
        )

    async def _act_default(self, user_id: str, user_input: str) -> dict:
        """Default act method for backward compatibility."""
        ctx = self.get_ctx(user_id)
        if self._is_demo():
            return self.ok(self.contextual_default(user_id), ["contextual_career"])

        context = memory.get_context_for_agent(user_id)
        default = self.contextual_default(user_id)
        location = ctx.city or default.get("location", "")

        # Get adaptive recommendation based on user preferences
        adaptive_rec = self._get_adaptive_recommendation(
            user_id,
            "career_internship",
            {"course": ctx.course, "city": ctx.city}
        )

        params = await self.think_json(
            f"CAMPUSOS USER CONTEXT:\n{ctx.to_prompt_block()}\nExtract role JSON from: {user_input[:800]}",
            '{"role": string, "location": string}',
            {"role": default.get("role", "intern"), "location": location},
            max_tokens=120,
        )
        role = params.get("role", default.get("role")) if isinstance(params, dict) else default.get("role")
        location = params.get("location", location) if isinstance(params, dict) else location
        if ctx.city and location.lower() not in ctx.city.lower():
            location = ctx.city

        # Track user preferences
        self._track_preference(user_id, "preferred_role", role, confidence=0.8)
        self._track_preference(user_id, "preferred_location", location, confidence=0.9)

        # Use retrieval layer for internships
        retrieval = get_retrieval_layer()
        listings = await retrieval.fetch("internships", f"{role} internship", filters={"city": location})

        prompt = (
            f"{context}\nRequest: {user_input[:1200]}\n"
            f"Role: {role} | City: {location} | Course: {ctx.course}\n"
            f"RETRIEVED: {listings}\n"
            f"ADAPTIVE RECOMMENDATION: {adaptive_rec}\n"
            "Return 3-4 internships as JSON for THIS city using retrieved data."
        )
        data = await self.think_json(prompt, CAREER_SYSTEM, default, max_tokens=750)
        memory.log_interaction(user_id, self.name, user_input, str(data)[:400])

        # Track interaction pattern
        self._track_interaction_pattern(
            user_id,
            "career_search",
            {"role": role, "location": location, "course": ctx.course},
            "success" if data.get("internships") else "no_results"
        )

        return self.ok(
            data,
            ["requirements_extracted", f"{len(data.get('internships', []))}_internships", "roadmap_created"],
        )
