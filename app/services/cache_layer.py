"""Cache layer for graceful degradation and fallback support."""

from __future__ import annotations

import asyncio
import hashlib
import json
import logging
import time
from datetime import datetime, timedelta
from typing import Any

logger = logging.getLogger(__name__)


class CacheEntry:
    """Single cache entry with metadata."""
    
    def __init__(self, key: str, value: Any, ttl_seconds: int = 3600):
        self.key = key
        self.value = value
        self.created_at = datetime.now()
        self.ttl_seconds = ttl_seconds
        self.hit_count = 0
    
    def is_expired(self) -> bool:
        """Check if cache entry has expired."""
        return datetime.now() > self.created_at + timedelta(seconds=self.ttl_seconds)
    
    def age_seconds(self) -> int:
        """Get age of cache entry in seconds."""
        return int((datetime.now() - self.created_at).total_seconds())


class CacheLayer:
    """In-memory cache layer with TTL and graceful degradation."""
    
    def __init__(self, max_size: int = 1000, default_ttl: int = 3600):
        self.max_size = max_size
        self.default_ttl = default_ttl
        self._cache: dict[str, CacheEntry] = {}
        self._stats = {
            "hits": 0,
            "misses": 0,
            "evictions": 0,
            "fallbacks": 0,
        }
    
    def _generate_key(self, prefix: str, *args: Any) -> str:
        """Generate cache key from arguments."""
        key_parts = [prefix]
        for arg in args:
            if isinstance(arg, (dict, list)):
                key_parts.append(json.dumps(arg, sort_keys=True))
            else:
                key_parts.append(str(arg))
        key_string = "|".join(key_parts)
        return hashlib.md5(key_string.encode()).hexdigest()[:32]
    
    def get(self, prefix: str, *args: Any) -> Any | None:
        """Get value from cache."""
        key = self._generate_key(prefix, *args)
        entry = self._cache.get(key)
        
        if entry is None:
            self._stats["misses"] += 1
            return None
        
        if entry.is_expired():
            del self._cache[key]
            self._stats["misses"] += 1
            self._stats["evictions"] += 1
            return None
        
        entry.hit_count += 1
        self._stats["hits"] += 1
        logger.debug(f"Cache hit for key: {key}")
        return entry.value
    
    def set(self, prefix: str, value: Any, *args: Any, ttl_seconds: int | None = None) -> None:
        """Set value in cache."""
        key = self._generate_key(prefix, *args)
        ttl = ttl_seconds or self.default_ttl
        
        # Evict oldest entries if cache is full
        if len(self._cache) >= self.max_size and key not in self._cache:
            self._evict_oldest()
        
        self._cache[key] = CacheEntry(key, value, ttl)
        logger.debug(f"Cache set for key: {key}, TTL: {ttl}s")
    
    def _evict_oldest(self) -> None:
        """Evict oldest cache entry."""
        if not self._cache:
            return
        
        oldest_key = min(self._cache.keys(), key=lambda k: self._cache[k].created_at)
        del self._cache[oldest_key]
        self._stats["evictions"] += 1
        logger.debug(f"Evicted oldest cache entry: {oldest_key}")
    
    def invalidate(self, prefix: str | None = None, *args: Any) -> int:
        """Invalidate cache entries matching prefix."""
        if prefix is None:
            count = len(self._cache)
            self._cache.clear()
            return count
        
        target_key = self._generate_key(prefix, *args)
        if target_key in self._cache:
            del self._cache[target_key]
            return 1
        
        # Invalidate all keys with this prefix
        prefix_hash = hashlib.md5(prefix.encode()).hexdigest()[:8]
        to_delete = [k for k in self._cache if k.startswith(prefix_hash)]
        for k in to_delete:
            del self._cache[k]
        return len(to_delete)
    
    def get_stats(self) -> dict[str, Any]:
        """Get cache statistics."""
        hit_rate = 0.0
        total = self._stats["hits"] + self._stats["misses"]
        if total > 0:
            hit_rate = self._stats["hits"] / total
        
        return {
            **self._stats,
            "size": len(self._cache),
            "max_size": self.max_size,
            "hit_rate": hit_rate,
        }
    
    def record_fallback(self) -> None:
        """Record a fallback event."""
        self._stats["fallbacks"] += 1


class GracefulDegradation:
    """Graceful degradation with cache, mock fallback, and retry logic."""
    
    def __init__(self, cache: CacheLayer):
        self.cache = cache
    
    async def execute_with_fallback(
        self,
        cache_prefix: str,
        cache_args: tuple,
        primary_fn,
        fallback_fn = None,
        mock_fn = None,
        ttl_seconds: int = 3600,
        retry_count: int = 2,
    ) -> dict[str, Any]:
        """Execute function with cache, retry, and fallback support."""
        # Try cache first
        cached = self.cache.get(cache_prefix, *cache_args)
        if cached is not None:
            logger.info(f"Cache hit for {cache_prefix}, returning cached result")
            return {
                "data": cached,
                "source": "cache",
                "cache_age_seconds": self.cache._cache.get(
                    self.cache._generate_key(cache_prefix, *cache_args)
                ).age_seconds() if self.cache._cache.get(
                    self.cache._generate_key(cache_prefix, *cache_args)
                ) else 0,
            }
        
        # Try primary function with retries
        last_error = None
        for attempt in range(retry_count):
            try:
                result = await primary_fn()
                # Cache successful result
                self.cache.set(cache_prefix, result, *cache_args, ttl_seconds=ttl_seconds)
                return {
                    "data": result,
                    "source": "live_api",
                    "attempts": attempt + 1,
                }
            except Exception as e:
                last_error = e
                logger.warning(f"Primary function attempt {attempt + 1} failed: {e}")
                if attempt < retry_count - 1:
                    await asyncio.sleep(0.5 * (attempt + 1))  # Exponential backoff
        
        # Try fallback function
        if fallback_fn:
            try:
                result = await fallback_fn()
                self.cache.set(cache_prefix, result, *cache_args, ttl_seconds=ttl_seconds)
                self.cache.record_fallback()
                return {
                    "data": result,
                    "source": "fallback_api",
                    "error": str(last_error),
                }
            except Exception as e:
                logger.warning(f"Fallback function failed: {e}")
        
        # Try mock function as last resort
        if mock_fn:
            try:
                result = await mock_fn()
                self.cache.set(cache_prefix, result, *cache_args, ttl_seconds=ttl_seconds)
                self.cache.record_fallback()
                return {
                    "data": result,
                    "source": "mock_fallback",
                    "error": str(last_error),
                    "_fallback": True,
                }
            except Exception as e:
                logger.error(f"Mock function failed: {e}")
        
        # All options failed
        return {
            "data": None,
            "source": "error",
            "error": str(last_error),
            "_fallback": True,
        }


# Global cache instance
cache_layer = CacheLayer(max_size=500, default_ttl=3600)
graceful_degradation = GracefulDegradation(cache_layer)


def get_cache() -> CacheLayer:
    """Get the global cache instance."""
    return cache_layer


def get_graceful_degradation() -> GracefulDegradation:
    """Get the global graceful degradation instance."""
    return graceful_degradation
