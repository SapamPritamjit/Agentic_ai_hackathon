from app.agents.base import BaseAgent
from app.core.schemas import GOVERNMENT_JSON_SCHEMA, JSON_RULES
from app.memory.memory import memory
from app.services.retrieval_layer import get_retrieval_layer
from app.services.scholarship_links import enrich_government_data

GOVERNMENT_SYSTEM = f"""You are CampusOS Government Agent for Indian students. {JSON_RULES}
Schema: {GOVERNMENT_JSON_SCHEMA}
Match scholarships to student's state, city, university, course, and category from USER CONTEXT.
For each scholarship include: why_match, eligibility_reason, missing_documents, next_action, deadline_urgency, scheme_type, application_progress (0-100).
Each scholarship MUST include valid https URLs: apply_url, official_url, pdf_url, track_url (use scholarships.gov.in for NSP schemes)."""


class GovernmentAgent(BaseAgent):
    def __init__(self):
        self.name = "GovernmentAgent"
        self.agent_key = "government"

    async def _act_with_model(self, user_id: str, user_input: str, model_config) -> dict:
        """Act method with model config for runtime routing."""
        ctx = self.get_ctx(user_id)

        context = memory.get_context_for_agent(user_id)
        default = self.contextual_default(user_id)

        # Use retrieval layer for scholarships
        retrieval = get_retrieval_layer()
        query = f"scholarship {ctx.state} {ctx.category} {ctx.course}"
        retrieval_results = await retrieval.fetch("scholarships", query, filters={"state": ctx.state})

        prompt = (
            f"{context}\n"
            f"CAMPUSOS USER CONTEXT:\n{ctx.to_prompt_block()}\n\n"
            f"Request: {user_input[:1200]}\n"
            f"RETRIEVED SCHOLARSHIPS: {retrieval_results}\n\n"
            "Return 3-5 scholarships with full eligibility reasoning for THIS student. "
            "Include state + central schemes. personalized_summary required."
        )
        data = await self.think_json(prompt, GOVERNMENT_SYSTEM, default, max_tokens=900, model_id=model_config.model_id)
        data = enrich_government_data(data)
        memory.log_interaction(user_id, self.name, user_input, str(data)[:400])
        return self.ok(
            data,
            ["scholarship_search", f"{len(data.get('scholarships', []))}_schemes"],
        )

    async def _act_default(self, user_id: str, user_input: str) -> dict:
        """Default act method for backward compatibility."""
        ctx = self.get_ctx(user_id)
        if self._is_demo():
            data = enrich_government_data(self.contextual_default(user_id))
            return self.ok(data, ["contextual_scholarships"])

        context = memory.get_context_for_agent(user_id)
        default = self.contextual_default(user_id)

        # Use retrieval layer for scholarships
        retrieval = get_retrieval_layer()
        query = f"scholarship {ctx.state} {ctx.category} {ctx.course}"
        retrieval_results = await retrieval.fetch("scholarships", query, filters={"state": ctx.state})

        prompt = (
            f"{context}\n"
            f"CAMPUSOS USER CONTEXT:\n{ctx.to_prompt_block()}\n\n"
            f"Request: {user_input[:1200]}\n"
            f"RETRIEVED SCHOLARSHIPS: {retrieval_results}\n\n"
            "Return 3-5 scholarships with full eligibility reasoning for THIS student. "
            "Include state + central schemes. personalized_summary required."
        )
        data = await self.think_json(prompt, GOVERNMENT_SYSTEM, default, max_tokens=900)
        data = enrich_government_data(data)
        memory.log_interaction(user_id, self.name, user_input, str(data)[:400])
        return self.ok(
            data,
            ["scholarship_search", f"{len(data.get('scholarships', []))}_schemes"],
        )
