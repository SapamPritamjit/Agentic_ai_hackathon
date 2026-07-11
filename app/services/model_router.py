"""Model routing system with Demo/Production profiles and fallback chains."""

from __future__ import annotations

import logging
from enum import Enum
from typing import Any

from app.core.config import get_settings

logger = logging.getLogger(__name__)


class RuntimeMode(str, Enum):
    """Runtime execution modes."""
    DEMO = "demo"
    PRODUCTION = "production"
    OFFLINE = "offline"


class ModelSize(str, Enum):
    """Model size classes."""
    SMALL = "small"  # 8B class
    MEDIUM = "medium"  # 30B class
    LARGE = "large"  # 70B class


class DataSource(str, Enum):
    """Data source indicators."""
    LIVE_API = "live_api"
    DEMO_RUNTIME = "demo_runtime"
    MOCK_FALLBACK = "mock_fallback"
    OFFLINE_CACHE = "offline_cache"


class ModelConfig:
    """Configuration for a specific model."""
    
    def __init__(
        self,
        model_id: str,
        size: ModelSize,
        provider: str,
        max_tokens: int = 2048,
        temperature: float = 0.7,
        latency_target_ms: int = 1000,
        cost_per_1k_tokens: float = 0.001,
    ):
        self.model_id = model_id
        self.size = size
        self.provider = provider
        self.max_tokens = max_tokens
        self.temperature = temperature
        self.latency_target_ms = latency_target_ms
        self.cost_per_1k_tokens = cost_per_1k_tokens


class ModelRouter:
    """Centralized model routing with mode-based selection and fallback chains."""
    
    def __init__(self, mode: RuntimeMode = RuntimeMode.DEMO):
        self.mode = mode
        self.current_data_source = DataSource.DEMO_RUNTIME if mode == RuntimeMode.DEMO else DataSource.LIVE_API
        self.latency_history: list[float] = []
        self.token_usage: dict[str, int] = {}
        self.preferred_model_id: str | None = None
        
        settings = get_settings()

        # Groq model configurations. Users can override this list with GROQ_MODEL_OPTIONS.
        self._models = {
            ModelSize.SMALL: [
                ModelConfig(settings.groq_fast_model, ModelSize.SMALL, "groq", 2048, 0.2, 700, 0.0001),
                ModelConfig("llama-3.1-8b-instant", ModelSize.SMALL, "groq", 2048, 0.2, 700, 0.0001),
                ModelConfig("llama3-8b-8192", ModelSize.SMALL, "groq", 2048, 0.2, 900, 0.0001),
                ModelConfig("gemma2-9b-it", ModelSize.SMALL, "groq", 2048, 0.2, 900, 0.0001),
            ],
            ModelSize.MEDIUM: [
                ModelConfig("mixtral-8x7b-32768", ModelSize.MEDIUM, "groq", 4096, 0.2, 1500, 0.0005),
            ],
            ModelSize.LARGE: [
                ModelConfig(settings.groq_deep_model, ModelSize.LARGE, "groq", 8192, 0.2, 3000, 0.002),
                ModelConfig("llama-3.3-70b-versatile", ModelSize.LARGE, "groq", 8192, 0.2, 3000, 0.002),
            ],
        }
        self._dedupe_models()
        
        # Agent-specific model preferences
        self._agent_preferences = {
            "finance": ModelSize.MEDIUM,  # Reasoning for budget analysis
            "career": ModelSize.MEDIUM,  # Matching and recommendations
            "academic": ModelSize.SMALL,  # Study planning
            "housing": ModelSize.SMALL,  # Location and listing analysis
            "government": ModelSize.SMALL,  # Scholarship matching
            "travel": ModelSize.SMALL,  # Route planning
            "orchestrator": ModelSize.MEDIUM,  # Intent classification
        }
    
    def select_model(self, agent: str | None = None) -> ModelConfig:
        """Select appropriate model based on mode and agent."""
        preferred = self._find_model(self.preferred_model_id)
        if preferred:
            return preferred

        # Determine target size based on mode
        if self.mode == RuntimeMode.DEMO:
            target_size = ModelSize.SMALL
        elif self.mode == RuntimeMode.PRODUCTION:
            target_size = ModelSize.LARGE
        else:  # OFFLINE
            target_size = ModelSize.SMALL
        
        # Override with agent preference if specified
        if agent and agent in self._agent_preferences:
            agent_size = self._agent_preferences[agent]
            # In demo mode, cap at small for speed
            if self.mode == RuntimeMode.DEMO and agent_size != ModelSize.SMALL:
                target_size = ModelSize.SMALL
            else:
                target_size = agent_size
        
        # Get models for target size
        models = self._models.get(target_size, self._models[ModelSize.SMALL])
        
        # Return first available model (could add load balancing here)
        return models[0] if models else self._models[ModelSize.SMALL][0]

    def set_preferred_model(self, model_id: str | None) -> None:
        """Set a user-selected Groq model. Use None/auto for agent-optimized routing."""
        clean = (model_id or "").strip()
        self.preferred_model_id = None if clean.lower() in {"", "auto"} else clean
        logger.info("Preferred Groq model set to: %s", self.preferred_model_id or "auto")

    def get_available_models(self) -> list[dict[str, str]]:
        """Return Groq models shown in the Streamlit selector."""
        seen: set[str] = set()
        out = [{"id": "auto", "label": "Auto - agent optimized", "size": "auto"}]
        for size, models in self._models.items():
            for model in models:
                if model.model_id in seen:
                    continue
                seen.add(model.model_id)
                out.append({
                    "id": model.model_id,
                    "label": f"{model.model_id} ({size.value})",
                    "size": size.value,
                })
        for model_id in get_settings().groq_model_options:
            if model_id not in seen:
                out.append({"id": model_id, "label": f"{model_id} (custom)", "size": "custom"})
                seen.add(model_id)
        return out

    def _find_model(self, model_id: str | None) -> ModelConfig | None:
        if not model_id:
            return None
        for models in self._models.values():
            for model in models:
                if model.model_id == model_id:
                    return model
        if model_id in get_settings().groq_model_options:
            return ModelConfig(model_id, ModelSize.SMALL, "groq", 4096, 0.2, 1200, 0.0005)
        return None

    def _dedupe_models(self) -> None:
        for size, models in self._models.items():
            seen: set[str] = set()
            unique = []
            for model in models:
                if model.model_id in seen:
                    continue
                seen.add(model.model_id)
                unique.append(model)
            self._models[size] = unique
    
    def get_fallback_chain(self, agent: str | None = None) -> list[ModelConfig]:
        """Get fallback chain for model selection."""
        primary = self.select_model(agent)
        fallbacks = []
        
        # Add smaller models as fallbacks
        if primary.size != ModelSize.SMALL:
            smaller = ModelSize.SMALL if primary.size == ModelSize.LARGE else ModelSize.SMALL
            fallbacks.extend(self._models.get(smaller, []))
        
        return [primary] + fallbacks
    
    def record_latency(self, latency_ms: float, model_id: str) -> None:
        """Record latency for monitoring."""
        self.latency_history.append(latency_ms)
        if len(self.latency_history) > 100:
            self.latency_history.pop(0)
        
        self.token_usage[model_id] = self.token_usage.get(model_id, 0) + 1
        logger.debug(f"Model {model_id} latency: {latency_ms:.0f}ms")
    
    def get_average_latency(self) -> float:
        """Get average latency across all calls."""
        if not self.latency_history:
            return 0.0
        return sum(self.latency_history) / len(self.latency_history)
    
    def set_data_source(self, source: DataSource) -> None:
        """Update current data source."""
        self.current_data_source = source
        logger.info(f"Data source changed to: {source}")
    
    def get_runtime_status(self) -> dict[str, Any]:
        """Get current runtime status for UI display."""
        return {
            "mode": self.mode.value,
            "data_source": self.current_data_source.value,
            "average_latency_ms": self.get_average_latency(),
            "total_calls": sum(self.token_usage.values()),
            "model_usage": self.token_usage.copy(),
            "selected_model": self.preferred_model_id or "auto",
            "available_models": self.get_available_models(),
        }


# Global model router instance
model_router = ModelRouter(mode=RuntimeMode.DEMO)


def get_model_router() -> ModelRouter:
    """Get the global model router instance."""
    return model_router


def set_runtime_mode(mode: RuntimeMode) -> None:
    """Set the global runtime mode."""
    model_router.mode = mode
    model_router.current_data_source = DataSource.DEMO_RUNTIME if mode == RuntimeMode.DEMO else DataSource.LIVE_API
    logger.info(f"Runtime mode set to: {mode}")
