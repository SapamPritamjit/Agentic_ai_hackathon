"""Enhanced execution engine with dependency-aware planning and cross-agent coordination."""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any

from utils.dates import due_in_days


class ExecutionEngine:
    """Central intelligence layer for task execution with dependency resolution."""
    
    def __init__(self):
        self.execution_memory: dict[str, dict] = {}
        self.completion_history: list[dict] = []
    
    def resolve_dependencies(self, tasks: list[dict]) -> list[dict]:
        """Topologically sort tasks based on dependencies."""
        if not tasks:
            return []
        
        # Build dependency graph
        task_map = {t["id"]: t for t in tasks}
        in_degree = {t["id"]: 0 for t in tasks}
        adj = {t["id"]: [] for t in tasks}
        
        for task in tasks:
            for dep in task.get("depends_on", []):
                # Map dependency category/agent to task IDs
                dep_tasks = [t for t in tasks if t.get("category") == dep or t.get("agent") == dep]
                for dep_task in dep_tasks:
                    adj[dep_task["id"]].append(task["id"])
                    in_degree[task["id"]] += 1
        
        # Topological sort
        queue = [tid for tid, deg in in_degree.items() if deg == 0]
        sorted_tasks = []
        
        while queue:
            tid = queue.pop(0)
            sorted_tasks.append(task_map[tid])
            
            for neighbor in adj[tid]:
                in_degree[neighbor] -= 1
                if in_degree[neighbor] == 0:
                    queue.append(neighbor)
        
        # Add any remaining tasks (cycles or missing deps)
        remaining = [task_map[tid] for tid in in_degree if tid not in sorted_tasks]
        sorted_tasks.extend(remaining)
        
        return sorted_tasks
    
    def calculate_execution_score(self, task: dict, context: dict | None = None) -> float:
        """Calculate execution priority score based on multiple factors."""
        context = context or {}
        score = 0.0
        
        # Priority weight (0-40 points)
        priority_weights = {"high": 40, "medium": 25, "low": 10}
        score += priority_weights.get(task.get("priority", "medium"), 25)
        
        # Urgency based on due date (0-30 points)
        due_days = task.get("due_days", 7)
        if due_days <= 1:
            score += 30
        elif due_days <= 3:
            score += 25
        elif due_days <= 5:
            score += 15
        else:
            score += 5
        
        # Agent importance (0-15 points)
        agent_importance = {
            "finance": 15,
            "government": 15,
            "career": 12,
            "academic": 10,
            "housing": 8,
            "travel": 5,
        }
        score += agent_importance.get(task.get("agent", "system"), 5)
        
        # Dependency satisfaction (0-15 points)
        deps = task.get("depends_on", [])
        if not deps:
            score += 15
        else:
            # Check if dependencies are completed
            completed_deps = sum(1 for dep in deps if self._is_dependency_completed(dep, context))
            score += (completed_deps / len(deps)) * 15 if deps else 15
        
        return score
    
    def _is_dependency_completed(self, dep: str, context: dict) -> bool:
        """Check if a dependency (category/agent) has completed tasks."""
        completed_categories = context.get("completed_categories", set())
        return dep in completed_categories
    
    def adaptive_reprioritize(self, tasks: list[dict], completed_task_ids: list[str]) -> list[dict]:
        """Reprioritize tasks based on completion history and context."""
        # Update completion history
        for tid in completed_task_ids:
            task = next((t for t in tasks if t["id"] == tid), None)
            if task:
                self.completion_history.append({
                    "task_id": tid,
                    "category": task.get("category"),
                    "agent": task.get("agent"),
                    "completed_at": datetime.now().isoformat(),
                })
        
        # Calculate new execution scores
        context = {
            "completed_categories": {h["category"] for h in self.completion_history},
            "completed_agents": {h["agent"] for h in self.completion_history},
        }
        
        for task in tasks:
            task["execution_score"] = self.calculate_execution_score(task, context)
        
        # Sort by execution score
        sorted_tasks = sorted(tasks, key=lambda t: t.get("execution_score", 0), reverse=True)
        
        return sorted_tasks
    
    def generate_execution_timeline(self, tasks: list[dict]) -> list[dict]:
        """Generate unified execution timeline with time blocks."""
        if not tasks:
            return []
        
        # Resolve dependencies first
        sorted_tasks = self.resolve_dependencies(tasks)
        
        # Calculate execution scores
        for task in sorted_tasks:
            task["execution_score"] = self.calculate_execution_score(task)
        
        # Sort by execution score
        sorted_tasks.sort(key=lambda t: t.get("execution_score", 0), reverse=True)
        
        # Generate timeline blocks
        timeline = []
        current_date = datetime.now().date()
        time_slot = 0
        
        for task in sorted_tasks:
            # Calculate offset based on priority and dependencies
            priority_offset = {
                "high": 0,
                "medium": 1,
                "low": 2,
            }.get(task.get("priority", "medium"), 1)
            
            dep_offset = len(task.get("depends_on", []))
            offset_days = priority_offset + dep_offset
            
            # Assign time slot
            task_date = current_date + timedelta(days=offset_days)
            
            timeline.append({
                "task_id": task["id"],
                "title": task.get("text", "")[:60],
                "body": f"{task.get('agent', '').title()} · {task.get('priority', '').upper()}",
                "date": task_date.isoformat(),
                "day_label": task_date.strftime("%a %d %b"),
                "priority": task.get("priority", "medium"),
                "agent": task.get("agent", "system"),
                "icon": task.get("icon", "→"),
                "execution_score": task.get("execution_score", 0),
                "dependencies": task.get("depends_on", []),
                "time_slot": time_slot,
            })
            
            time_slot += 1
        
        return timeline
    
    def detect_conflicts(self, tasks: list[dict]) -> list[dict]:
        """Detect potential conflicts in task execution."""
        conflicts = []
        
        # Check for time conflicts (same day, high priority)
        by_date = {}
        for task in tasks:
            due = task.get("due_date", "")
            if due:
                by_date.setdefault(due, []).append(task)
        
        for date, date_tasks in by_date.items():
            high_priority = [t for t in date_tasks if t.get("priority") == "high"]
            if len(high_priority) > 2:
                conflicts.append({
                    "type": "time_conflict",
                    "date": date,
                    "tasks": [t["id"] for t in high_priority],
                    "message": f"Multiple high-priority tasks on {date}",
                })
        
        # Check for dependency cycles
        task_map = {t["id"]: t for t in tasks}
        for task in tasks:
            for dep in task.get("depends_on", []):
                dep_task = next((t for t in tasks if t.get("category") == dep), None)
                if dep_task and task.get("category") in dep_task.get("depends_on", []):
                    conflicts.append({
                        "type": "dependency_cycle",
                        "tasks": [task["id"], dep_task["id"]],
                        "message": f"Circular dependency: {task.get('category')} ↔ {dep}",
                    })
        
        return conflicts
    
    def get_execution_summary(self, tasks: list[dict]) -> dict:
        """Generate execution summary statistics."""
        total = len(tasks)
        completed = sum(1 for t in tasks if t.get("completed"))
        pending = total - completed
        
        by_priority = {"high": 0, "medium": 0, "low": 0}
        by_agent = {}
        
        for task in tasks:
            by_priority[task.get("priority", "medium")] += 1
            agent = task.get("agent", "system")
            by_agent[agent] = by_agent.get(agent, 0) + 1
        
        return {
            "total_tasks": total,
            "completed": completed,
            "pending": pending,
            "completion_rate": completed / total if total > 0 else 0,
            "by_priority": by_priority,
            "by_agent": by_agent,
            "has_dependencies": sum(1 for t in tasks if t.get("depends_on")),
        }


# Global execution engine instance
execution_engine = ExecutionEngine()
