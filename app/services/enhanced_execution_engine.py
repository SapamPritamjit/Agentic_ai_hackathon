"""Enhanced execution engine with parallel task execution, dependency graph, retry queue, and timeout handling."""

from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from typing import Any, Callable

from app.core.logging_config import logger

logger = logging.getLogger(__name__)


class TaskStatus(Enum):
    """Status of a task in the execution engine."""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    RETRYING = "retrying"
    TIMEOUT = "timeout"


@dataclass
class Task:
    """Represents a task in the execution engine."""
    task_id: str
    task_func: Callable
    args: tuple = field(default_factory=tuple)
    kwargs: dict = field(default_factory=dict)
    dependencies: list[str] = field(default_factory=list)
    timeout_seconds: float = 30.0
    max_retries: int = 3
    retry_delay_seconds: float = 1.0
    status: TaskStatus = TaskStatus.PENDING
    result: Any = None
    error: Exception | None = None
    retry_count: int = 0
    started_at: datetime | None = None
    completed_at: datetime | None = None


@dataclass
class ExecutionResult:
    """Result of a task execution."""
    task_id: str
    status: TaskStatus
    result: Any = None
    error: Exception | None = None
    execution_time_seconds: float = 0.0
    retry_count: int = 0


class DependencyGraph:
    """Manages task dependencies and execution order."""
    
    def __init__(self):
        self.tasks: dict[str, Task] = {}
        self.adjacency_list: dict[str, set[str]] = {}
    
    def add_task(self, task: Task) -> None:
        """Add a task to the dependency graph."""
        self.tasks[task.task_id] = task
        self.adjacency_list[task.task_id] = set(task.dependencies)
        logger.debug(f"Added task {task.task_id} with dependencies {task.dependencies}")
    
    def get_ready_tasks(self) -> list[Task]:
        """Get tasks that are ready to execute (all dependencies completed)."""
        ready = []
        for task_id, task in self.tasks.items():
            if task.status == TaskStatus.PENDING:
                deps = self.adjacency_list.get(task_id, set())
                if all(
                    self.tasks.get(dep, Task("", lambda: None)).status == TaskStatus.COMPLETED
                    for dep in deps
                ):
                    ready.append(task)
        return ready
    
    def has_cycle(self) -> bool:
        """Check if the dependency graph has cycles."""
        visited = set()
        recursion_stack = set()
        
        def dfs(task_id: str) -> bool:
            visited.add(task_id)
            recursion_stack.add(task_id)
            
            for neighbor in self.adjacency_list.get(task_id, set()):
                if neighbor not in visited:
                    if dfs(neighbor):
                        return True
                elif neighbor in recursion_stack:
                    return True
            
            recursion_stack.remove(task_id)
            return False
        
        for task_id in self.tasks:
            if task_id not in visited:
                if dfs(task_id):
                    return True
        
        return False
    
    def get_execution_order(self) -> list[str]:
        """Get topological order of task execution."""
        in_degree = {task_id: len(deps) for task_id, deps in self.adjacency_list.items()}
        queue = [task_id for task_id, degree in in_degree.items() if degree == 0]
        order = []
        
        while queue:
            task_id = queue.pop(0)
            order.append(task_id)
            
            for neighbor in self.adjacency_list.get(task_id, set()):
                in_degree[neighbor] -= 1
                if in_degree[neighbor] == 0:
                    queue.append(neighbor)
        
        return order


class RetryQueue:
    """Manages retry queue for failed tasks."""
    
    def __init__(self):
        self.queue: list[Task] = []
        self._lock = asyncio.Lock()
    
    async def add(self, task: Task) -> None:
        """Add a task to the retry queue."""
        async with self._lock:
            if task.retry_count < task.max_retries:
                task.status = TaskStatus.RETRYING
                self.queue.append(task)
                logger.info(f"Added task {task.task_id} to retry queue (attempt {task.retry_count + 1}/{task.max_retries})")
            else:
                task.status = TaskStatus.FAILED
                logger.error(f"Task {task.task_id} exceeded max retries ({task.max_retries})")
    
    async def get_next(self) -> Task | None:
        """Get the next task to retry."""
        async with self._lock:
            if self.queue:
                return self.queue.pop(0)
            return None
    
    async def size(self) -> int:
        """Get the size of the retry queue."""
        async with self._lock:
            return len(self.queue)


class EnhancedExecutionEngine:
    """Enhanced execution engine with parallel execution, retries, and timeouts."""
    
    def __init__(self, max_parallel_tasks: int = 5):
        self.max_parallel_tasks = max_parallel_tasks
        self.dependency_graph = DependencyGraph()
        self.retry_queue = RetryQueue()
        self._execution_semaphore = asyncio.Semaphore(max_parallel_tasks)
        self._results: dict[str, ExecutionResult] = {}
    
    def add_task(
        self,
        task_id: str,
        task_func: Callable,
        args: tuple = (),
        kwargs: dict | None = None,
        dependencies: list[str] | None = None,
        timeout_seconds: float = 30.0,
        max_retries: int = 3,
        retry_delay_seconds: float = 1.0,
    ) -> None:
        """Add a task to the execution engine."""
        task = Task(
            task_id=task_id,
            task_func=task_func,
            args=args,
            kwargs=kwargs or {},
            dependencies=dependencies or [],
            timeout_seconds=timeout_seconds,
            max_retries=max_retries,
            retry_delay_seconds=retry_delay_seconds,
        )
        self.dependency_graph.add_task(task)
    
    async def execute_all(self) -> dict[str, ExecutionResult]:
        """Execute all tasks with dependency resolution and parallel execution."""
        try:
            # Check for cycles
            if self.dependency_graph.has_cycle():
                raise ValueError("Dependency graph contains cycles")
            
            # Execute tasks in dependency order with parallel execution
            while True:
                ready_tasks = self.dependency_graph.get_ready_tasks()
                
                if not ready_tasks:
                    # Check if there are tasks in retry queue
                    retry_task = await self.retry_queue.get_next()
                    if retry_task:
                        await asyncio.sleep(retry_task.retry_delay_seconds)
                        ready_tasks = [retry_task]
                    else:
                        # No more tasks to execute
                        break
                
                # Execute ready tasks in parallel
                execution_tasks = []
                for task in ready_tasks[:self.max_parallel_tasks]:
                    execution_tasks.append(self._execute_task(task))
                
                results = await asyncio.gather(*execution_tasks, return_exceptions=True)
                
                # Process results
                for task, result in zip(ready_tasks, results):
                    if isinstance(result, Exception):
                        logger.error(f"Task {task.task_id} failed with exception: {result}")
                        await self.retry_queue.add(task)
                    else:
                        self._results[task.task_id] = result
                
                # Check if all tasks are completed or failed
                all_done = all(
                    task.status in (TaskStatus.COMPLETED, TaskStatus.FAILED)
                    for task in self.dependency_graph.tasks.values()
                )
                
                if all_done:
                    break
            
            return self._results
        except Exception as e:
            logger.error(f"Execution failed: {e}")
            raise
    
    async def _execute_task(self, task: Task) -> ExecutionResult:
        """Execute a single task with timeout and retry handling."""
        async with self._execution_semaphore:
            task.status = TaskStatus.RUNNING
            task.started_at = datetime.now()
            
            try:
                # Execute with timeout
                result = await asyncio.wait_for(
                    task.task_func(*task.args, **task.kwargs),
                    timeout=task.timeout_seconds,
                )
                
                task.status = TaskStatus.COMPLETED
                task.result = result
                task.completed_at = datetime.now()
                
                execution_time = (task.completed_at - task.started_at).total_seconds()
                
                return ExecutionResult(
                    task_id=task.task_id,
                    status=TaskStatus.COMPLETED,
                    result=result,
                    execution_time_seconds=execution_time,
                    retry_count=task.retry_count,
                )
            except asyncio.TimeoutError:
                task.status = TaskStatus.TIMEOUT
                task.error = asyncio.TimeoutError(f"Task {task.task_id} timed out after {task.timeout_seconds}s")
                task.retry_count += 1
                task.completed_at = datetime.now()
                
                await self.retry_queue.add(task)
                
                return ExecutionResult(
                    task_id=task.task_id,
                    status=TaskStatus.TIMEOUT,
                    error=task.error,
                    retry_count=task.retry_count,
                )
            except Exception as e:
                task.status = TaskStatus.FAILED
                task.error = e
                task.retry_count += 1
                task.completed_at = datetime.now()
                
                await self.retry_queue.add(task)
                
                return ExecutionResult(
                    task_id=task.task_id,
                    status=TaskStatus.FAILED,
                    error=e,
                    retry_count=task.retry_count,
                )
    
    def get_results(self) -> dict[str, ExecutionResult]:
        """Get all execution results."""
        return self._results
    
    def get_task_status(self, task_id: str) -> TaskStatus:
        """Get the status of a specific task."""
        task = self.dependency_graph.tasks.get(task_id)
        return task.status if task else TaskStatus.PENDING
    
    def reset(self) -> None:
        """Reset the execution engine for a new execution."""
        self.dependency_graph = DependencyGraph()
        self.retry_queue = RetryQueue()
        self._results = {}


# Global instance
enhanced_execution_engine = EnhancedExecutionEngine()


def get_enhanced_execution_engine() -> EnhancedExecutionEngine:
    """Get the global enhanced execution engine instance."""
    return enhanced_execution_engine
