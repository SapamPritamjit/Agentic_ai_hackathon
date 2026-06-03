"""Action Center — task aggregation + semantic deduplication + execution planning."""

from __future__ import annotations

from app.services.task_dedup import deduplicate_tasks

from services.execution_engine import execution_engine
from services.task_aggregator import collect_raw_tasks


def build_action_center(formatted: dict, task_result: dict | None = None) -> list[dict]:
    """Build enhanced action center with execution planning."""
    raw = collect_raw_tasks(formatted, task_result)
    deduped = deduplicate_tasks(raw)
    
    # Apply execution engine enhancements
    resolved = execution_engine.resolve_dependencies(deduped)
    scored = execution_engine.adaptive_reprioritize(resolved, [])
    
    return scored


def build_execution_timeline(tasks: list[dict]) -> list[dict]:
    """Generate unified execution timeline from tasks."""
    return execution_engine.generate_execution_timeline(tasks)


def get_execution_summary(tasks: list[dict]) -> dict:
    """Get execution summary statistics."""
    return execution_engine.get_execution_summary(tasks)


def detect_execution_conflicts(tasks: list[dict]) -> list[dict]:
    """Detect potential conflicts in task execution."""
    return execution_engine.detect_conflicts(tasks)
