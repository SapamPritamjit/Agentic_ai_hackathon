"""Logging stabilization utility for aggregating repeated errors and deduplicating warnings."""

from __future__ import annotations

import logging
import time
from collections import defaultdict
from typing import Any

logger = logging.getLogger(__name__)


class RateLimitedLogger:
    """Rate-limited logging to prevent log spam."""
    
    def __init__(self, cooldown_seconds: float = 60.0):
        self.cooldown_seconds = cooldown_seconds
        self._last_log_time: dict[str, float] = {}
    
    def should_log(self, key: str) -> bool:
        """Check if a log should be emitted based on rate limiting."""
        current_time = time.time()
        last_time = self._last_log_time.get(key, 0)
        
        if current_time - last_time >= self.cooldown_seconds:
            self._last_log_time[key] = current_time
            return True
        return False
    
    def warning(self, key: str, message: str) -> None:
        """Log a warning with rate limiting."""
        if self.should_log(key):
            logger.warning(message)
    
    def error(self, key: str, message: str) -> None:
        """Log an error with rate limiting."""
        if self.should_log(key):
            logger.error(message)


class ErrorAggregator:
    """Aggregates repeated errors to prevent log spam."""
    
    def __init__(self, max_count: int = 10, window_seconds: float = 60.0):
        self.max_count = max_count
        self.window_seconds = window_seconds
        self._error_counts: defaultdict[str, list[float]] = defaultdict(list)
    
    def record_error(self, error_key: str) -> None:
        """Record an error occurrence."""
        current_time = time.time()
        self._error_counts[error_key].append(current_time)
        
        # Clean old errors outside the window
        self._error_counts[error_key] = [
            t for t in self._error_counts[error_key]
            if current_time - t < self.window_seconds
        ]
    
    def should_log(self, error_key: str) -> bool:
        """Check if an error should be logged based on aggregation."""
        count = len(self._error_counts[error_key])
        
        # Log first error, then every max_count errors
        if count == 1:
            return True
        if count % self.max_count == 0:
            return True
        return False
    
    def get_summary(self) -> dict:
        """Get a summary of aggregated errors."""
        current_time = time.time()
        summary = {}
        
        for error_key, timestamps in self._error_counts.items():
            recent_count = len([
                t for t in timestamps
                if current_time - t < self.window_seconds
            ])
            if recent_count > 0:
                summary[error_key] = recent_count
        
        return summary


class TelemetrySuppressor:
    """Suppresses telemetry warnings to prevent log pollution."""
    
    def __init__(self):
        self._suppressed_messages: set[str] = set()
        self._suppression_count: defaultdict[str, int] = defaultdict(int)
    
    def should_suppress(self, message: str) -> bool:
        """Check if a telemetry message should be suppressed."""
        telemetry_keywords = [
            "telemetry",
            "posthog",
            "capture()",
            "anonymized_telemetry",
        ]
        
        message_lower = message.lower()
        is_telemetry = any(keyword in message_lower for keyword in telemetry_keywords)
        
        if is_telemetry:
            # Generate a key for this type of message
            message_key = message_lower[:100]
            
            if message_key in self._suppressed_messages:
                self._suppression_count[message_key] += 1
                return True
            
            # First time seeing this telemetry message - suppress it and count
            self._suppressed_messages.add(message_key)
            self._suppression_count[message_key] = 1
            return True
        
        return False
    
    def log_suppressed_count(self) -> None:
        """Log the count of suppressed telemetry messages."""
        if self._suppression_count:
            total_suppressed = sum(self._suppression_count.values())
            logger.info(f"Suppressed {total_suppressed} telemetry warnings to prevent log pollution")


# Global instances
rate_limited_logger = RateLimitedLogger(cooldown_seconds=60.0)
error_aggregator = ErrorAggregator(max_count=10, window_seconds=60.0)
telemetry_suppressor = TelemetrySuppressor()


def get_rate_limited_logger() -> RateLimitedLogger:
    """Get the global rate-limited logger instance."""
    return rate_limited_logger


def get_error_aggregator() -> ErrorAggregator:
    """Get the global error aggregator instance."""
    return error_aggregator


def get_telemetry_suppressor() -> TelemetrySuppressor:
    """Get the global telemetry suppressor instance."""
    return telemetry_suppressor


def log_with_aggregation(level: str, message: str, error_key: str | None = None) -> None:
    """Log a message with error aggregation and rate limiting."""
    # Check if this is a telemetry message that should be suppressed
    if telemetry_suppressor.should_suppress(message):
        return
    
    # Use error aggregation if error_key is provided
    if error_key:
        error_aggregator.record_error(error_key)
        if not error_aggregator.should_log(error_key):
            return
    
    # Log the message
    if level == "warning":
        logger.warning(message)
    elif level == "error":
        logger.error(message)
    elif level == "info":
        logger.info(message)
    else:
        logger.debug(message)


def log_periodic_summary() -> None:
    """Log periodic summaries of aggregated errors and suppressed telemetry."""
    error_summary = error_aggregator.get_summary()
    
    if error_summary:
        logger.info(f"Error aggregation summary (last 60s): {error_summary}")
    
    telemetry_suppressor.log_suppressed_count()
