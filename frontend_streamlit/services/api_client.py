"""CampusOS runtime client for HTTP API or Streamlit-local execution."""

from __future__ import annotations

import asyncio
import logging
import os
import time
from typing import Any

logger = logging.getLogger(__name__)


class CampusOSClient:
    def __init__(self, base_url: str | None = None):
        configured = base_url if base_url is not None else os.getenv("CAMPUSOS_API_URL", "local")
        configured = (configured or "local").strip()
        self.local_mode = configured.lower() in {"", "local", "streamlit", "in-process", "inprocess"}
        self.base_url = "" if self.local_mode else configured.rstrip("/")
        self._cache: dict[str, tuple[Any, float]] = {}
        self._cache_ttl = 300
        self._last_formatted: dict | None = None

    def _cache_key(self, method: str, endpoint: str, **kwargs) -> str:
        import hashlib
        import json

        key_str = f"{method}:{endpoint}:{json.dumps(kwargs, sort_keys=True)}"
        return hashlib.md5(key_str.encode()).hexdigest()[:16]

    def _get_from_cache(self, key: str) -> Any | None:
        if key in self._cache:
            value, timestamp = self._cache[key]
            if time.time() - timestamp < self._cache_ttl:
                return value
            del self._cache[key]
        return None

    def _set_cache(self, key: str, value: Any) -> None:
        self._cache[key] = (value, time.time())
        if len(self._cache) > 100:
            oldest_key = min(self._cache.keys(), key=lambda k: self._cache[k][1])
            del self._cache[oldest_key]

    def _safe_request(
        self,
        method: str,
        endpoint: str,
        max_retries: int = 2,
        base_delay: float = 1.0,
        use_cache: bool = False,
        **kwargs,
    ) -> Any | None:
        try:
            import requests
        except ImportError:
            logger.error("requests is required for HTTP API mode. Install requirements.txt.")
            return None

        url = f"{self.base_url}{endpoint}"

        if use_cache and method == "GET":
            cache_key = self._cache_key(method, endpoint, **kwargs)
            cached = self._get_from_cache(cache_key)
            if cached is not None:
                logger.info("Cache hit for %s", endpoint)
                return cached

        for attempt in range(max_retries):
            try:
                resp = requests.request(method, url, **kwargs)
                resp.raise_for_status()
                if use_cache and method == "GET":
                    cache_key = self._cache_key(method, endpoint, **kwargs)
                    self._set_cache(cache_key, resp)
                return resp
            except requests.exceptions.HTTPError as exc:
                logger.warning("HTTP error on attempt %d for %s: %s", attempt + 1, endpoint, exc)
                break
            except (requests.exceptions.Timeout, requests.exceptions.ConnectionError) as exc:
                logger.warning("Request error on attempt %d for %s: %s", attempt + 1, endpoint, exc)
                if attempt < max_retries - 1:
                    time.sleep(base_delay * (2**attempt))
            except Exception:
                logger.exception("Unexpected request error on attempt %d for %s", attempt + 1, endpoint)
                break

        logger.error("All attempts failed for %s", endpoint)
        return None

    def health(self) -> dict:
        if self.local_mode:
            return self._local_health()

        resp = self._safe_request("GET", "/health", timeout=5, use_cache=True)
        if resp:
            return resp.json()
        return {"status": "unreachable", "agents": []}

    def get_providers_health(self) -> dict:
        if self.local_mode:
            try:
                router = self._local_router()
                return {
                    "active_provider": router.get_active_provider(),
                    "health_status": {},
                    "provider_stats": router.get_all_stats(),
                    "runtime": "streamlit-local",
                }
            except Exception as exc:
                logger.warning("Local provider stats unavailable: %s", exc)
                return {"active_provider": "mock", "health_status": {}, "provider_stats": []}

        resp = self._safe_request("GET", "/providers/health", timeout=5, use_cache=True)
        if resp:
            return resp.json()
        return {"active_provider": "unknown", "health_status": {}, "provider_stats": []}

    def update_profile(self, profile: dict) -> bool:
        if self.local_mode:
            try:
                from app.core.user_context import resolve_user_context, set_active_context
                from app.memory.memory import memory

                user_id = profile.get("user_id") or "student_001"
                clean_profile = {
                    key: value
                    for key, value in profile.items()
                    if key != "user_id" and value not in (None, "")
                }
                memory.store_user_profile(user_id, clean_profile)
                ctx = resolve_user_context(user_id, overrides=clean_profile)
                set_active_context(user_id, ctx)
                return True
            except Exception as exc:
                logger.exception("Local profile update failed: %s", exc)
                return False

        resp = self._safe_request(
            "POST",
            "/profile",
            json=profile,
            timeout=10,
            max_retries=1,
        )
        return resp is not None

    def run_task(self, user_id: str, task: str, demo: bool = False, groq_model: str | None = None) -> dict:
        if self.local_mode:
            return self._run_task_local(user_id, task, demo, groq_model)

        resp = self._safe_request(
            "POST",
            "/task",
            json={
                "user_id": user_id,
                "task": task,
                "auto_execute": True,
                "demo": demo,
                "groq_model": groq_model or "auto",
            },
            timeout=300,
            max_retries=2,
        )
        if resp:
            return resp.json()
        return {
            "status": "failed",
            "error": "API unavailable - check connection or try demo mode",
            "results": {},
            "agents_activated": [],
            "_fallback": True,
        }

    def get_formatted(self, user_id: str) -> dict:
        if self.local_mode:
            if self._last_formatted:
                return self._last_formatted
            try:
                from app.memory.memory import memory

                return memory.get(user_id, "last_interaction") or empty_formatted()
            except Exception as exc:
                logger.warning("Local formatted payload unavailable: %s", exc)
                return empty_formatted()

        resp = self._safe_request(
            "GET",
            f"/task/{user_id}/formatted",
            timeout=30,
            max_retries=1,
            use_cache=True,
        )
        if resp:
            return resp.json()
        return empty_formatted()

    def _run_task_local(self, user_id: str, task: str, demo: bool, groq_model: str | None) -> dict:
        try:
            from app.memory.memory import memory
            from app.orchestrator import orchestrator
            from app.services.formatter import build_formatted_memory
            from app.tools.calendar_tool import calendar_tool

            result = _run_async(
                orchestrator.route_and_execute(
                    user_id,
                    task,
                    force_demo=demo,
                    selected_model=groq_model,
                )
            )
            result.setdefault("status", "complete")
            formatted = memory.get(user_id, "last_interaction")
            if not formatted:
                formatted = build_formatted_memory(
                    task,
                    set(result.get("agents_activated", [])),
                    result.get("results", {}),
                    len(getattr(calendar_tool, "events_created", [])),
                    result.get("agent_status", {}),
                )
                memory.store(user_id, "last_interaction", formatted)
            self._last_formatted = formatted
            return result
        except Exception as exc:
            logger.exception("Local CampusOS execution failed")
            return {
                "status": "failed",
                "error": str(exc),
                "results": {},
                "agents_activated": [],
                "_fallback": True,
            }

    def _local_health(self) -> dict:
        try:
            from app.core.config import get_settings
            from app.orchestrator import orchestrator
            from app.tools.calendar_tool import calendar_tool

            settings = get_settings()
            return {
                "status": "healthy",
                "version": settings.app_version,
                "runtime": "streamlit-local",
                "agents": list(orchestrator.agents.keys()),
                "calendar_events": len(calendar_tool.events_created),
                "memory": "active",
                "groq_configured": bool(settings.groq_api_key),
                "tavily_configured": bool(settings.tavily_api_key),
                "demo_mode": settings.demo_mode,
                "model": settings.groq_fast_model,
                "available_models": settings.groq_model_options,
            }
        except Exception as exc:
            logger.exception("Local health check failed")
            return {"status": "offline", "runtime": "streamlit-local", "error": str(exc), "agents": []}

    @staticmethod
    def _local_router():
        from app.services.llm_provider_router import get_llm_provider_router

        router = get_llm_provider_router()
        router.initialize()
        return router


def _run_async(coro):
    try:
        asyncio.get_running_loop()
    except RuntimeError:
        return asyncio.run(coro)

    import concurrent.futures

    with concurrent.futures.ThreadPoolExecutor(max_workers=1) as executor:
        return executor.submit(lambda: asyncio.run(coro)).result()


def empty_formatted(task: str = "") -> dict[str, Any]:
    return {
        "input": task,
        "housing": {"listings": [], "commute_tips": []},
        "career": {"internships": [], "skill_roadmap_weeks": []},
        "academic": {"weeks": [], "tips": []},
        "government": {"scholarships": [], "application_steps": []},
        "finance": {"breakdown": {}, "savings_tips": []},
        "travel": {"stays": [], "itinerary": []},
        "internships": [],
        "scholarships": [],
        "budget": {},
    }
