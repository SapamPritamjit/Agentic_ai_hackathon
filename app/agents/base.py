"""Base agent with strict JSON responses and fallbacks."""

from typing import Any

from app.core.logging_config import logger
from app.models.llm import LLMFactory
from app.services.personalization_memory import get_personalization_memory


class BaseAgent:
    name: str = "BaseAgent"
    agent_key: str = "base"
    _force_demo: bool = False

    def _is_demo(self) -> bool:
        from app.core.config import get_settings
        return get_settings().demo_mode or self._force_demo

    def get_ctx(self, user_id: str):
        from app.core.user_context import get_user_context
        return get_user_context(user_id)
    
    def _track_preference(self, user_id: str, preference_key: str, preference_value: Any, confidence: float = 1.0):
        """Track a user preference."""
        try:
            personalization = get_personalization_memory()
            personalization.store_preference(user_id, preference_key, preference_value, confidence)
        except Exception as e:
            logger.error(f"Failed to track preference: {e}")
    
    def _get_preference(self, user_id: str, preference_key: str, default: Any = None) -> Any:
        """Get a user preference."""
        try:
            personalization = get_personalization_memory()
            return personalization.get_preference(user_id, preference_key, default)
        except Exception as e:
            logger.error(f"Failed to get preference: {e}")
            return default
    
    def _track_interaction_pattern(self, user_id: str, interaction_type: str, context: dict, outcome: str):
        """Track an interaction pattern for learning."""
        try:
            personalization = get_personalization_memory()
            personalization.store_interaction_pattern(user_id, interaction_type, context, outcome)
        except Exception as e:
            logger.error(f"Failed to track interaction pattern: {e}")
    
    def _get_adaptive_recommendation(self, user_id: str, recommendation_type: str, context: dict) -> dict:
        """Get adaptive recommendation based on user patterns."""
        try:
            personalization = get_personalization_memory()
            return personalization.get_adaptive_recommendation(user_id, recommendation_type, context)
        except Exception as e:
            logger.error(f"Failed to get adaptive recommendation: {e}")
            return {"type": recommendation_type, "context": context, "confidence": 0.3}

    def contextual_default(self, user_id: str) -> dict:
        from app.services.contextual_generators import generate_for_agent
        return generate_for_agent(self.agent_key, self.get_ctx(user_id))

    async def think_json(
        self,
        prompt: str,
        system: str,
        default: dict | list,
        max_tokens: int = 700,
        model_id: str | None = None,
    ) -> Any:
        return await LLMFactory.think_json(
            prompt,
            system,
            default,
            max_tokens=max_tokens,
            model_id=model_id,
        )

    async def act(self, user_id: str, user_input: str, model_config=None) -> dict:
        """Base act method to be overridden by subclasses."""
        if model_config:
            return await self._act_with_model(user_id, user_input, model_config)
        return await self._act_default(user_id, user_input)

    async def _act_with_model(self, user_id: str, user_input: str, model_config) -> dict:
        """Act method with model config - to be overridden."""
        return await self._act_default(user_id, user_input)

    async def _act_default(self, user_id: str, user_input: str) -> dict:
        """Default act method - to be overridden by subclasses."""
        return self.ok({}, [])

    def ok(self, data: dict | list, actions: list[str] | None = None) -> dict:
        return {
            "agent": self.agent_key,
            "status": "success",
            "data": data,
            "actions_taken": actions or [],
        }

    def fail(self, message: str, fallback_data: dict | list) -> dict:
        logger.warning("%s failed: %s — using fallback JSON", self.agent_key, message)
        payload = fallback_data if isinstance(fallback_data, dict) else {"items": fallback_data}
        if isinstance(payload, dict):
            payload["_fallback"] = True
        return {
            "agent": self.agent_key,
            "status": "error",
            "error": message,
            "data": payload,
            "actions_taken": ["fallback_json_used"],
        }
