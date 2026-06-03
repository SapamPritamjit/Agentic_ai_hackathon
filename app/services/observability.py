"""Production-grade observability system with structured logging, request tracing, performance metrics, and developer dashboard."""

from __future__ import annotations

import json
import logging
import time
import uuid
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

from app.core.logging_config import logger

logger = logging.getLogger(__name__)


@dataclass
class RequestTrace:
    """Represents a request trace for observability."""
    trace_id: str
    request_id: str
    user_id: str
    endpoint: str
    method: str
    started_at: datetime
    completed_at: datetime | None = None
    duration_ms: float = 0.0
    status: str = "pending"
    error: str | None = None
    metadata: dict = field(default_factory=dict)
    spans: list[dict] = field(default_factory=list)


@dataclass
class PerformanceMetric:
    """Represents a performance metric."""
    name: str
    value: float
    unit: str
    timestamp: datetime
    tags: dict = field(default_factory=dict)


class ObservabilitySystem:
    """Production-grade observability system."""
    
    def __init__(self):
        self._traces: dict[str, RequestTrace] = {}
        self._metrics: list[PerformanceMetric] = []
        self._counters: defaultdict[str, int] = defaultdict(int)
        self._gauges: defaultdict[str, float] = defaultdict(float)
        self._histograms: defaultdict[str, list[float]] = defaultdict(list)
        self._enabled = True
    
    def create_trace(
        self,
        user_id: str,
        endpoint: str,
        method: str = "POST",
        metadata: dict | None = None,
    ) -> RequestTrace:
        """Create a new request trace."""
        trace_id = str(uuid.uuid4())
        request_id = str(uuid.uuid4())
        
        trace = RequestTrace(
            trace_id=trace_id,
            request_id=request_id,
            user_id=user_id,
            endpoint=endpoint,
            method=method,
            started_at=datetime.now(),
            metadata=metadata or {},
        )
        
        self._traces[trace_id] = trace
        logger.info(f"Created trace {trace_id} for user {user_id}")
        
        return trace
    
    def complete_trace(
        self,
        trace_id: str,
        status: str = "success",
        error: str | None = None,
    ) -> None:
        """Complete a request trace."""
        if trace_id in self._traces:
            trace = self._traces[trace_id]
            trace.completed_at = datetime.now()
            trace.duration_ms = (trace.completed_at - trace.started_at).total_seconds() * 1000
            trace.status = status
            trace.error = error
            
            # Record duration metric
            self.record_histogram("request_duration_ms", trace.duration_ms, {
                "endpoint": trace.endpoint,
                "status": status,
            })
            
            logger.info(
                f"Completed trace {trace_id} | status={status} | duration={trace.duration_ms:.2f}ms"
            )
    
    def add_span(
        self,
        trace_id: str,
        operation: str,
        started_at: datetime,
        completed_at: datetime,
        metadata: dict | None = None,
    ) -> None:
        """Add a span to a trace."""
        if trace_id in self._traces:
            span = {
                "operation": operation,
                "started_at": started_at.isoformat(),
                "completed_at": completed_at.isoformat(),
                "duration_ms": (completed_at - started_at).total_seconds() * 1000,
                "metadata": metadata or {},
            }
            self._traces[trace_id].spans.append(span)
            
            # Record span duration metric
            self.record_histogram(f"span_duration_ms_{operation}", span["duration_ms"])
    
    def record_counter(self, name: str, value: int = 1, tags: dict | None = None) -> None:
        """Record a counter metric."""
        if self._enabled:
            self._counters[f"{name}_{json.dumps(tags or {}, sort_keys=True)}"] += value
    
    def record_gauge(self, name: str, value: float, tags: dict | None = None) -> None:
        """Record a gauge metric."""
        if self._enabled:
            key = f"{name}_{json.dumps(tags or {}, sort_keys=True)}"
            self._gauges[key] = value
    
    def record_histogram(self, name: str, value: float, tags: dict | None = None) -> None:
        """Record a histogram metric."""
        if self._enabled:
            key = f"{name}_{json.dumps(tags or {}, sort_keys=True)}"
            self._histograms[key].append(value)
            
            # Keep only last 1000 values per histogram
            if len(self._histograms[key]) > 1000:
                self._histograms[key] = self._histograms[key][-1000:]
    
    def increment_counter(self, name: str, tags: dict | None = None) -> None:
        """Increment a counter metric."""
        self.record_counter(name, 1, tags)
    
    def get_trace(self, trace_id: str) -> RequestTrace | None:
        """Get a trace by ID."""
        return self._traces.get(trace_id)
    
    def get_user_traces(self, user_id: str, limit: int = 50) -> list[RequestTrace]:
        """Get traces for a specific user."""
        user_traces = [
            trace for trace in self._traces.values()
            if trace.user_id == user_id
        ]
        return sorted(user_traces, key=lambda t: t.started_at, reverse=True)[:limit]
    
    def get_metrics_summary(self) -> dict:
        """Get a summary of all metrics."""
        return {
            "counters": dict(self._counters),
            "gauges": dict(self._gauges),
            "histograms": {
                key: {
                    "count": len(values),
                    "min": min(values) if values else 0,
                    "max": max(values) if values else 0,
                    "avg": sum(values) / len(values) if values else 0,
                    "p50": sorted(values)[len(values) // 2] if values else 0,
                    "p95": sorted(values)[int(len(values) * 0.95)] if values and len(values) > 0 else 0,
                    "p99": sorted(values)[int(len(values) * 0.99)] if values and len(values) > 0 else 0,
                }
                for key, values in self._histograms.items()
            },
        }
    
    def get_recent_traces(self, limit: int = 100) -> list[dict]:
        """Get recent traces."""
        recent = sorted(
            self._traces.values(),
            key=lambda t: t.started_at,
            reverse=True,
        )[:limit]
        
        return [
            {
                "trace_id": t.trace_id,
                "user_id": t.user_id,
                "endpoint": t.endpoint,
                "method": t.method,
                "status": t.status,
                "duration_ms": t.duration_ms,
                "started_at": t.started_at.isoformat(),
                "span_count": len(t.spans),
            }
            for t in recent
        ]
    
    def get_performance_stats(self) -> dict:
        """Get performance statistics."""
        traces = list(self._traces.values())
        
        if not traces:
            return {"total_requests": 0}
        
        durations = [t.duration_ms for t in traces if t.completed_at]
        successful = [t for t in traces if t.status == "success"]
        failed = [t for t in traces if t.status == "error"]
        
        return {
            "total_requests": len(traces),
            "successful_requests": len(successful),
            "failed_requests": len(failed),
            "success_rate": len(successful) / len(traces) if traces else 0,
            "avg_duration_ms": sum(durations) / len(durations) if durations else 0,
            "p50_duration_ms": sorted(durations)[len(durations) // 2] if durations else 0,
            "p95_duration_ms": sorted(durations)[int(len(durations) * 0.95)] if durations and len(durations) > 0 else 0,
            "p99_duration_ms": sorted(durations)[int(len(durations) * 0.99)] if durations and len(durations) > 0 else 0,
        }
    
    def cleanup_old_traces(self, hours: int = 24) -> None:
        """Clean up traces older than specified hours."""
        cutoff = datetime.now() - timedelta(hours=hours)
        
        to_remove = [
            trace_id for trace_id, trace in self._traces.items()
            if trace.started_at < cutoff
        ]
        
        for trace_id in to_remove:
            del self._traces[trace_id]
        
        logger.info(f"Cleaned up {len(to_remove)} old traces")
    
    def reset_metrics(self) -> None:
        """Reset all metrics."""
        self._counters.clear()
        self._gauges.clear()
        self._histograms.clear()
        logger.info("Reset all metrics")


# Global instance
observability_system = ObservabilitySystem()


def get_observability_system() -> ObservabilitySystem:
    """Get the global observability system instance."""
    return observability_system


# Import timedelta for cleanup
from datetime import timedelta
