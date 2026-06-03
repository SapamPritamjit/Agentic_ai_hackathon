from app.agents.base import BaseAgent
from app.core.schemas import FINANCE_JSON_SCHEMA, JSON_RULES
from app.memory.memory import memory

FINANCE_SYSTEM = f"""You are CampusOS Finance Agent. {JSON_RULES}
Schema: {FINANCE_JSON_SCHEMA}
Use the student's city and monthly_budget from USER CONTEXT exactly."""


class FinanceAgent(BaseAgent):
    def __init__(self):
        self.name = "FinanceAgent"
        self.agent_key = "finance"

    async def _act_with_model(self, user_id: str, user_input: str, model_config) -> dict:
        """Act method with model config for runtime routing."""
        ctx = self.get_ctx(user_id)
        
        context = memory.get_context_for_agent(user_id)
        default = self.contextual_default(user_id)
        prompt = (
            f"{context}\nRequest: {user_input[:1500]}\n"
            f"Allocate budget for city={ctx.city}, total=₹{int(ctx.monthly_budget)}."
        )

        data = await self.think_json(prompt, FINANCE_SYSTEM, default, model_id=model_config.model_id)
        data["city"] = ctx.city or data.get("city", "")
        memory.log_interaction(user_id, self.name, user_input, str(data)[:400])

        breakdown = data.get("breakdown", {})
        return {
            **self.ok(data, ["budget_created", "savings_analyzed"]),
            "budget": breakdown,
            "budget_breakdown": breakdown,
            "model_used": model_config.model_id,
        }

    async def _act_default(self, user_id: str, user_input: str) -> dict:
        """Default act method for backward compatibility."""
        ctx = self.get_ctx(user_id)
        if self._is_demo():
            data = self.contextual_default(user_id)
            breakdown = data.get("breakdown", {})
            return {**self.ok(data, ["contextual_budget"]), "budget": breakdown, "budget_breakdown": breakdown}

        context = memory.get_context_for_agent(user_id)
        default = self.contextual_default(user_id)
        prompt = (
            f"{context}\nRequest: {user_input[:1500]}\n"
            f"Allocate budget for city={ctx.city}, total=₹{int(ctx.monthly_budget)}."
        )

        data = await self.think_json(prompt, FINANCE_SYSTEM, default)
        data["city"] = ctx.city or data.get("city", "")
        memory.log_interaction(user_id, self.name, user_input, str(data)[:400])

        breakdown = data.get("breakdown", {})
        return {
            **self.ok(data, ["budget_created", "savings_analyzed"]),
            "budget": breakdown,
            "budget_breakdown": breakdown,
        }
