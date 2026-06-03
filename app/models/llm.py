from app.core.config import get_settings
from app.core.json_utils import parse_json
from app.core.logging_config import logger
from app.services.llm_provider_router import get_llm_provider_router

_JSON_SYSTEM_SUFFIX = (
    "\n\nOUTPUT RULES: Return ONLY valid JSON. "
    "No markdown, no code fences, no text before or after the JSON."
)


class LLMFactory:
    _settings = get_settings()
    FAST_MODEL = _settings.groq_fast_model
    DEEP_MODEL = _settings.groq_deep_model
    FALLBACK_MODEL = _settings.groq_fallback_model

    @staticmethod
    async def _call_provider(
        model: str,
        prompt: str,
        system: str,
        temperature: float,
        max_tokens: int,
    ) -> str:
        """Call LLM through provider router with automatic failover."""
        router = get_llm_provider_router()
        router.initialize()
        
        result = await router.call(model, prompt, system, temperature, max_tokens)
        
        if result.success:
            if result.fallback_used:
                logger.warning(f"Provider fallback used: {result.provider}")
            return result.content
        else:
            logger.error(f"All providers failed: {result.error}")
            raise RuntimeError(f"LLM providers unavailable: {result.error}")

    @staticmethod
    async def think_fast(prompt: str, system: str = "", max_tokens: int = 500, model_id: str | None = None) -> str:
        model = model_id or LLMFactory.FAST_MODEL
        return await LLMFactory._call_provider(
            model, prompt, system, 0.2, max_tokens
        )

    @staticmethod
    async def think_deep(prompt: str, system: str = "", max_tokens: int = 700, model_id: str | None = None) -> str:
        """Uses the same lightweight model as think_fast to avoid 429s."""
        model = model_id or (LLMFactory.DEEP_MODEL if get_settings().use_large_model else LLMFactory.FAST_MODEL)
        return await LLMFactory._call_provider(model, prompt, system, 0.25, max_tokens)

    @staticmethod
    async def think_json(
        prompt: str,
        system: str,
        default: dict | list,
        max_tokens: int = 700,
        model_id: str | None = None,
    ) -> dict | list:
        """Strict JSON parse with graceful fallback to `default`."""
        full_system = (system or "") + _JSON_SYSTEM_SUFFIX
        try:
            raw = await LLMFactory.think_fast(prompt, full_system, max_tokens=max_tokens, model_id=model_id)
            parsed = parse_json(raw, default)
            if isinstance(default, dict) and isinstance(parsed, dict):
                return parsed
            if isinstance(default, list) and isinstance(parsed, list):
                return parsed
            return default
        except Exception as exc:
            logger.warning("think_json fallback: %s", exc)
            if isinstance(default, dict):
                return {**default, "_fallback": True, "_error": str(exc)[:120]}
            return default

    @staticmethod
    async def think(prompt: str, system: str = "", fast: bool = False, model_id: str | None = None) -> str:
        if fast:
            return await LLMFactory.think_fast(prompt, system, model_id=model_id)
        return await LLMFactory.think_deep(prompt, system, model_id=model_id)
