"""Simple in-memory TTL cache for geocoding and LLM intent classification."""

import hashlib
import time
from typing import Any, Callable, TypeVar

from app.core.config import get_settings

T = TypeVar("T")


class TTLCache:
    def __init__(self, ttl_seconds: int | None = None, max_size: int = 256):
        self.ttl = ttl_seconds or get_settings().cache_ttl_seconds
        self.max_size = max_size
        self._store: dict[str, tuple[float, Any]] = {}

    def _key(self, prefix: str, payload: str) -> str:
        digest = hashlib.sha256(payload.encode()).hexdigest()[:16]
        return f"{prefix}:{digest}"

    def get(self, prefix: str, payload: str) -> Any | None:
        key = self._key(prefix, payload)
        entry = self._store.get(key)
        if not entry:
            return None
        expires_at, value = entry
        if time.time() > expires_at:
            del self._store[key]
            return None
        return value

    def set(self, prefix: str, payload: str, value: Any) -> None:
        if len(self._store) >= self.max_size:
            oldest = min(self._store.items(), key=lambda x: x[1][0])[0]
            del self._store[oldest]
        key = self._key(prefix, payload)
        self._store[key] = (time.time() + self.ttl, value)

    def get_or_set_sync(self, prefix: str, payload: str, factory: Callable[[], T]) -> T:
        cached = self.get(prefix, payload)
        if cached is not None:
            return cached
        value = factory()
        self.set(prefix, payload, value)
        return value


llm_cache = TTLCache(ttl_seconds=120, max_size=64)
geocode_cache = TTLCache(ttl_seconds=600, max_size=128)
