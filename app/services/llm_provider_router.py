"""LLM Provider Abstraction Layer with unified interface, automatic failover, retry logic, and latency tracking."""

from __future__ import annotations

import asyncio
import logging
import time
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from typing import Any

import httpx

from app.core.config import get_settings
from app.core.json_utils import parse_json
from app.core.logging_config import logger

logger = logging.getLogger(__name__)


class ProviderStatus(Enum):
    """Status of an LLM provider."""
    ONLINE = "online"
    DEGRADED = "degraded"
    OFFLINE = "offline"
    RECOVERING = "recovering"


class ProviderType(Enum):
    """Type of LLM provider."""
    GROQ = "groq"
    OPENAI = "openai"
    OLLAMA = "ollama"
    MOCK = "mock"


@dataclass
class ProviderResult:
    """Result from an LLM provider."""
    success: bool
    provider: str
    model: str
    latency_ms: int
    fallback_used: bool
    error: str | None = None
    content: Any = None


@dataclass
class ProviderConfig:
    """Configuration for an LLM provider."""
    provider_type: ProviderType
    name: str
    base_url: str
    api_key: str | None = None
    models: list[str] = field(default_factory=list)
    timeout_seconds: float = 30.0
    max_retries: int = 3
    retry_delay_seconds: float = 1.0
    enabled: bool = True


class CircuitBreaker:
    """Circuit breaker pattern for provider resilience."""
    
    def __init__(self, failure_threshold: int = 5, cooldown_seconds: float = 60.0):
        self.failure_threshold = failure_threshold
        self.cooldown_seconds = cooldown_seconds
        self.failure_count = 0
        self.last_failure_time = None
        self.state = "closed"  # closed, open, half-open
    
    def record_success(self) -> None:
        """Record a successful request."""
        self.failure_count = 0
        self.state = "closed"
    
    def record_failure(self) -> None:
        """Record a failed request."""
        self.failure_count += 1
        self.last_failure_time = datetime.now()
        
        if self.failure_count >= self.failure_threshold:
            self.state = "open"
            logger.warning(f"Circuit breaker opened after {self.failure_count} failures")
    
    def can_attempt(self) -> bool:
        """Check if a request can be attempted."""
        if self.state == "closed":
            return True
        
        if self.state == "open":
            if self.last_failure_time:
                cooldown_elapsed = (datetime.now() - self.last_failure_time).total_seconds()
                if cooldown_elapsed > self.cooldown_seconds:
                    self.state = "half-open"
                    logger.info("Circuit breaker entering half-open state")
                    return True
            return False
        
        if self.state == "half-open":
            return True
        
        return False


class LLMProvider:
    """Base class for LLM providers."""
    
    def __init__(self, config: ProviderConfig):
        self.config = config
        self.status = ProviderStatus.ONLINE
        self.circuit_breaker = CircuitBreaker()
        self.request_count = 0
        self.success_count = 0
        self.failure_count = 0
        self.total_latency_ms = 0
    
    async def health_check(self) -> bool:
        """Check if the provider is healthy."""
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.get(
                    f"{self.config.base_url.replace('/chat/completions', '/models')}",
                    headers={"Authorization": f"Bearer {self.config.api_key}"} if self.config.api_key else {},
                )
                is_healthy = response.status_code == 200
                self.status = ProviderStatus.ONLINE if is_healthy else ProviderStatus.OFFLINE
                return is_healthy
        except Exception as e:
            logger.error(f"Health check failed for {self.config.name}: {e}")
            self.status = ProviderStatus.OFFLINE
            return False
    
    async def call(
        self,
        model: str,
        prompt: str,
        system: str,
        temperature: float = 0.2,
        max_tokens: int = 500,
    ) -> ProviderResult:
        """Call the LLM provider with retry logic."""
        if not self.circuit_breaker.can_attempt():
            return ProviderResult(
                success=False,
                provider=self.config.name,
                model=model,
                latency_ms=0,
                fallback_used=False,
                error="Circuit breaker is open",
            )
        
        self.request_count += 1
        start_time = time.time()
        
        for attempt in range(self.config.max_retries):
            try:
                result = await self._call_impl(model, prompt, system, temperature, max_tokens)
                latency_ms = int((time.time() - start_time) * 1000)
                
                self.success_count += 1
                self.total_latency_ms += latency_ms
                self.circuit_breaker.record_success()
                
                return ProviderResult(
                    success=True,
                    provider=self.config.name,
                    model=model,
                    latency_ms=latency_ms,
                    fallback_used=False,
                    content=result,
                )
            except Exception as e:
                if attempt < self.config.max_retries - 1:
                    await asyncio.sleep(self.config.retry_delay_seconds * (2 ** attempt))
                    continue
                
                latency_ms = int((time.time() - start_time) * 1000)
                self.failure_count += 1
                self.circuit_breaker.record_failure()
                
                return ProviderResult(
                    success=False,
                    provider=self.config.name,
                    model=model,
                    latency_ms=latency_ms,
                    fallback_used=False,
                    error=str(e),
                )
        
        return ProviderResult(
            success=False,
            provider=self.config.name,
            model=model,
            latency_ms=0,
            fallback_used=False,
            error="Max retries exceeded",
        )
    
    async def _call_impl(
        self,
        model: str,
        prompt: str,
        system: str,
        temperature: float,
        max_tokens: int,
    ) -> str:
        """Implementation of the provider call - to be overridden by subclasses."""
        raise NotImplementedError
    
    def get_stats(self) -> dict:
        """Get provider statistics."""
        avg_latency = self.total_latency_ms / self.success_count if self.success_count > 0 else 0
        success_rate = self.success_count / self.request_count if self.request_count > 0 else 0
        
        return {
            "provider": self.config.name,
            "status": self.status.value,
            "request_count": self.request_count,
            "success_count": self.success_count,
            "failure_count": self.failure_count,
            "success_rate": success_rate,
            "avg_latency_ms": avg_latency,
            "circuit_breaker_state": self.circuit_breaker.state,
        }


class GroqProvider(LLMProvider):
    """Groq LLM provider."""
    
    async def _call_impl(
        self,
        model: str,
        prompt: str,
        system: str,
        temperature: float,
        max_tokens: int,
    ) -> str:
        settings = get_settings()
        limits = httpx.Limits(max_keepalive_connections=5, max_connections=10)
        prompt = prompt[: settings.max_prompt_chars]
        
        async with httpx.AsyncClient(timeout=self.config.timeout_seconds, limits=limits) as client:
            response = await client.post(
                self.config.base_url,
                headers={
                    "Authorization": f"Bearer {self.config.api_key}",
                    "Content-Type": "application/json",
                },
                json={
                    "model": model,
                    "messages": [
                        {"role": "system", "content": system},
                        {"role": "user", "content": prompt},
                    ],
                    "temperature": temperature,
                    "max_tokens": max_tokens,
                },
            )
            response.raise_for_status()
            
            data = response.json()
            if "choices" not in data:
                msg = data.get("error", {}).get("message", "Unknown Groq error")
                raise RuntimeError(msg)
            
            return data["choices"][0]["message"]["content"]


class OpenAIProvider(LLMProvider):
    """OpenAI LLM provider."""
    
    async def _call_impl(
        self,
        model: str,
        prompt: str,
        system: str,
        temperature: float,
        max_tokens: int,
    ) -> str:
        settings = get_settings()
        limits = httpx.Limits(max_keepalive_connections=5, max_connections=10)
        prompt = prompt[: settings.max_prompt_chars]
        
        async with httpx.AsyncClient(timeout=self.config.timeout_seconds, limits=limits) as client:
            response = await client.post(
                self.config.base_url,
                headers={
                    "Authorization": f"Bearer {self.config.api_key}",
                    "Content-Type": "application/json",
                },
                json={
                    "model": model,
                    "messages": [
                        {"role": "system", "content": system},
                        {"role": "user", "content": prompt},
                    ],
                    "temperature": temperature,
                    "max_tokens": max_tokens,
                },
            )
            response.raise_for_status()
            
            data = response.json()
            if "choices" not in data:
                msg = data.get("error", {}).get("message", "Unknown OpenAI error")
                raise RuntimeError(msg)
            
            return data["choices"][0]["message"]["content"]


class MockProvider(LLMProvider):
    """Mock LLM provider for fallback."""
    
    async def health_check(self) -> bool:
        """Mock provider is always healthy."""
        return True
    
    async def _call_impl(
        self,
        model: str,
        prompt: str,
        system: str,
        temperature: float,
        max_tokens: int,
    ) -> str:
        await asyncio.sleep(0.1)
        return "Mock response for testing purposes."


class LLMProviderRouter:
    """Router for LLM providers with automatic failover."""
    
    def __init__(self):
        self.providers: list[LLMProvider] = []
        self.current_provider_index = 0
        self._initialized = False
    
    def initialize(self) -> None:
        """Initialize providers from configuration."""
        if self._initialized:
            return
        
        settings = get_settings()
        
        # Groq provider (primary)
        if settings.groq_api_key:
            groq_config = ProviderConfig(
                provider_type=ProviderType.GROQ,
                name="groq",
                base_url=settings.groq_url,
                api_key=settings.groq_api_key,
                models=[settings.groq_fast_model, settings.groq_deep_model, settings.groq_fallback_model],
                timeout_seconds=30.0,
                max_retries=3,
                retry_delay_seconds=1.0,
                enabled=True,
            )
            self.providers.append(GroqProvider(groq_config))
        
        # OpenAI provider (secondary)
        openai_key = get_settings().groq_api_key  # Reuse for now, should be separate
        if openai_key:
            openai_config = ProviderConfig(
                provider_type=ProviderType.OPENAI,
                name="openai",
                base_url="https://api.openai.com/v1/chat/completions",
                api_key=openai_key,
                models=["gpt-3.5-turbo", "gpt-4"],
                timeout_seconds=30.0,
                max_retries=3,
                retry_delay_seconds=1.0,
                enabled=True,
            )
            self.providers.append(OpenAIProvider(openai_config))
        
        # Mock provider (fallback)
        mock_config = ProviderConfig(
            provider_type=ProviderType.MOCK,
            name="mock",
            base_url="http://localhost:8000/mock",  # Dummy URL for health check
            api_key=None,
            models=["mock"],
            timeout_seconds=1.0,
            max_retries=0,
            retry_delay_seconds=0.0,
            enabled=True,
        )
        self.providers.append(MockProvider(mock_config))
        
        self._initialized = True
        logger.info(f"Initialized {len(self.providers)} LLM providers")
    
    async def call(
        self,
        model: str,
        prompt: str,
        system: str,
        temperature: float = 0.2,
        max_tokens: int = 500,
    ) -> ProviderResult:
        """Call LLM with automatic failover."""
        if not self._initialized:
            self.initialize()
        
        for i, provider in enumerate(self.providers):
            if not provider.config.enabled:
                continue
            
            logger.info(f"Attempting provider {provider.config.name} (attempt {i + 1}/{len(self.providers)})")
            
            result = await provider.call(model, prompt, system, temperature, max_tokens)
            
            if result.success:
                if i > 0:
                    logger.info(f"Provider {provider.config.name} succeeded after fallback")
                return result
            else:
                logger.warning(f"Provider {provider.config.name} failed: {result.error}")
        
        # All providers failed, return mock as last resort
        logger.error("All providers failed, using mock fallback")
        return ProviderResult(
            success=False,
            provider="mock",
            model=model,
            latency_ms=0,
            fallback_used=True,
            error="All providers failed",
        )
    
    async def health_check_all(self) -> dict[str, bool]:
        """Health check all providers."""
        if not self._initialized:
            self.initialize()
        
        results = {}
        for provider in self.providers:
            results[provider.config.name] = await provider.health_check()
        return results
    
    def get_all_stats(self) -> list[dict]:
        """Get statistics for all providers."""
        if not self._initialized:
            self.initialize()
        
        return [provider.get_stats() for provider in self.providers]
    
    def get_active_provider(self) -> str:
        """Get the name of the active provider."""
        if not self._initialized:
            self.initialize()
        
        for provider in self.providers:
            if provider.config.enabled and provider.status == ProviderStatus.ONLINE:
                return provider.config.name
        
        return "mock"


# Global instance
llm_provider_router = LLMProviderRouter()


def get_llm_provider_router() -> LLMProviderRouter:
    """Get the global LLM provider router instance."""
    return llm_provider_router
