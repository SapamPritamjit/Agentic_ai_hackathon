"""API client — isolated from UI for future React migration."""

from __future__ import annotations

import logging
import os
import time
from typing import Any

import requests

logger = logging.getLogger(__name__)


class CampusOSClient:
    def __init__(self, base_url: str | None = None):
        self.base_url = (base_url or os.getenv("CAMPUSOS_API_URL", "http://127.0.0.1:8000")).rstrip("/")
        self._cache: dict[str, tuple[Any, float]] = {}  # Simple in-memory cache
        self._cache_ttl = 300  # 5 minutes

    def _cache_key(self, method: str, endpoint: str, **kwargs) -> str:
        """Generate cache key from request parameters."""
        import hashlib
        import json
        key_str = f"{method}:{endpoint}:{json.dumps(kwargs, sort_keys=True)}"
        return hashlib.md5(key_str.encode()).hexdigest()[:16]

    def _get_from_cache(self, key: str) -> Any | None:
        """Get value from cache if not expired."""
        if key in self._cache:
            value, timestamp = self._cache[key]
            if time.time() - timestamp < self._cache_ttl:
                return value
            else:
                del self._cache[key]
        return None

    def _set_cache(self, key: str, value: Any) -> None:
        """Set value in cache."""
        self._cache[key] = (value, time.time())
        # Limit cache size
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
        **kwargs
    ) -> requests.Response | None:
        """Execute HTTP request with retry logic, cache, and error handling."""
        url = f"{self.base_url}{endpoint}"
        
        # Try cache first for GET requests
        if use_cache and method == "GET":
            cache_key = self._cache_key(method, endpoint, **kwargs)
            cached = self._get_from_cache(cache_key)
            if cached is not None:
                logger.info(f"Cache hit for {endpoint}")
                return cached
        
        last_exception = None
        
        for attempt in range(max_retries):
            try:
                resp = requests.request(method, url, **kwargs)
                resp.raise_for_status()
                
                # Cache successful GET responses
                if use_cache and method == "GET":
                    cache_key = self._cache_key(method, endpoint, **kwargs)
                    self._set_cache(cache_key, resp)
                
                return resp
            except requests.exceptions.Timeout as exc:
                last_exception = exc
                logger.warning("Timeout on attempt %d for %s: %s", attempt + 1, endpoint, str(exc))
                if attempt < max_retries - 1:
                    time.sleep(base_delay * (2 ** attempt))
            except requests.exceptions.ConnectionError as exc:
                last_exception = exc
                logger.warning("Connection error on attempt %d for %s: %s", attempt + 1, endpoint, str(exc))
                if attempt < max_retries - 1:
                    time.sleep(base_delay * (2 ** attempt))
            except requests.exceptions.HTTPError as exc:
                last_exception = exc
                logger.warning("HTTP error on attempt %d for %s: %s", attempt + 1, endpoint, str(exc))
                # Don't retry HTTP errors (4xx, 5xx)
                break
            except Exception as exc:
                last_exception = exc
                logger.exception("Unexpected error on attempt %d for %s", attempt + 1, endpoint)
                break
        
        logger.error("All attempts failed for %s", endpoint)
        return None

    def health(self) -> dict:
        """Check API health with graceful fallback."""
        resp = self._safe_request("GET", "/health", timeout=5, use_cache=True)
        if resp:
            return resp.json()
        return {"status": "unreachable", "agents": []}

    def get_providers_health(self) -> dict:
        """Get LLM provider health and statistics."""
        resp = self._safe_request("GET", "/providers/health", timeout=5, use_cache=True)
        if resp:
            return resp.json()
        return {"active_provider": "unknown", "health_status": {}, "provider_stats": []}

    def update_profile(self, profile: dict) -> bool:
        """Update user profile with error handling."""
        resp = self._safe_request(
            "POST",
            "/profile",
            json=profile,
            timeout=10,
            max_retries=1
        )
        return resp is not None

    def run_task(self, user_id: str, task: str, demo: bool = False) -> dict:
        """Execute task with enhanced error handling."""
        resp = self._safe_request(
            "POST",
            "/task",
            json={"user_id": user_id, "task": task, "auto_execute": True, "demo": demo},
            timeout=300,
            max_retries=2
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
        """Get formatted results with graceful fallback."""
        resp = self._safe_request(
            "GET",
            f"/task/{user_id}/formatted",
            timeout=30,
            max_retries=1,
            use_cache=True
        )
        if resp:
            return resp.json()
        return empty_formatted()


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
