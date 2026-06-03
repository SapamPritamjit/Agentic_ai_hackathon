"""Persistent task state layer for SQLite persistence of completed actions, execution history, and timeline continuity."""

from __future__ import annotations

import json
import logging
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Any

from app.core.logging_config import logger

logger = logging.getLogger(__name__)


class PersistentTaskState:
    """Persistent task state using SQLite for cross-session continuity."""
    
    def __init__(self, db_path: str | None = None):
        if db_path is None:
            db_path = "campusos_tasks.db"
        
        self.db_path = Path(db_path)
        self._init_db()
    
    def _init_db(self) -> None:
        """Initialize SQLite database with required tables."""
        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.execute("""
                    CREATE TABLE IF NOT EXISTS completed_actions (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        user_id TEXT NOT NULL,
                        action_id TEXT NOT NULL,
                        action_type TEXT NOT NULL,
                        action_data TEXT NOT NULL,
                        completed_at TEXT NOT NULL,
                        session_id TEXT,
                        UNIQUE(user_id, action_id)
                    )
                """)
                
                conn.execute("""
                    CREATE TABLE IF NOT EXISTS execution_history (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        user_id TEXT NOT NULL,
                        task TEXT NOT NULL,
                        agents TEXT NOT NULL,
                        results TEXT NOT NULL,
                        runtime_status TEXT NOT NULL,
                        executed_at TEXT NOT NULL,
                        session_id TEXT
                    )
                """)
                
                conn.execute("""
                    CREATE TABLE IF NOT EXISTS timeline_events (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        user_id TEXT NOT NULL,
                        event_type TEXT NOT NULL,
                        event_data TEXT NOT NULL,
                        timestamp TEXT NOT NULL,
                        session_id TEXT
                    )
                """)
                
                conn.execute("""
                    CREATE TABLE IF NOT EXISTS task_state (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        user_id TEXT NOT NULL,
                        state_key TEXT NOT NULL,
                        state_value TEXT NOT NULL,
                        updated_at TEXT NOT NULL,
                        UNIQUE(user_id, state_key)
                    )
                """)
                
                conn.commit()
                logger.info(f"Initialized persistent task state database at {self.db_path}")
        except Exception as e:
            logger.error(f"Failed to initialize database: {e}")
    
    def store_completed_action(
        self,
        user_id: str,
        action_id: str,
        action_type: str,
        action_data: dict,
        session_id: str | None = None,
    ) -> None:
        """Store a completed action."""
        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.execute(
                    """
                    INSERT OR REPLACE INTO completed_actions
                    (user_id, action_id, action_type, action_data, completed_at, session_id)
                    VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (
                        user_id,
                        action_id,
                        action_type,
                        json.dumps(action_data),
                        datetime.now().isoformat(),
                        session_id,
                    ),
                )
                conn.commit()
                logger.info(f"Stored completed action {action_id} for user {user_id}")
        except Exception as e:
            logger.error(f"Failed to store completed action: {e}")
    
    def get_completed_actions(
        self,
        user_id: str,
        action_type: str | None = None,
        limit: int = 100,
    ) -> list[dict]:
        """Get completed actions for a user."""
        try:
            with sqlite3.connect(self.db_path) as conn:
                if action_type:
                    cursor = conn.execute(
                        """
                        SELECT action_id, action_type, action_data, completed_at, session_id
                        FROM completed_actions
                        WHERE user_id = ? AND action_type = ?
                        ORDER BY completed_at DESC
                        LIMIT ?
                        """,
                        (user_id, action_type, limit),
                    )
                else:
                    cursor = conn.execute(
                        """
                        SELECT action_id, action_type, action_data, completed_at, session_id
                        FROM completed_actions
                        WHERE user_id = ?
                        ORDER BY completed_at DESC
                        LIMIT ?
                        """,
                        (user_id, limit),
                    )
                
                actions = []
                for row in cursor:
                    actions.append({
                        "action_id": row[0],
                        "action_type": row[1],
                        "action_data": json.loads(row[2]),
                        "completed_at": row[3],
                        "session_id": row[4],
                    })
                
                return actions
        except Exception as e:
            logger.error(f"Failed to get completed actions: {e}")
            return []
    
    def store_execution_history(
        self,
        user_id: str,
        task: str,
        agents: list[str],
        results: dict,
        runtime_status: dict,
        session_id: str | None = None,
    ) -> None:
        """Store execution history."""
        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.execute(
                    """
                    INSERT INTO execution_history
                    (user_id, task, agents, results, runtime_status, executed_at, session_id)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        user_id,
                        task,
                        json.dumps(agents),
                        json.dumps(results),
                        json.dumps(runtime_status),
                        datetime.now().isoformat(),
                        session_id,
                    ),
                )
                conn.commit()
                logger.info(f"Stored execution history for user {user_id}")
        except Exception as e:
            logger.error(f"Failed to store execution history: {e}")
    
    def get_execution_history(
        self,
        user_id: str,
        limit: int = 50,
    ) -> list[dict]:
        """Get execution history for a user."""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.execute(
                    """
                    SELECT task, agents, results, runtime_status, executed_at, session_id
                    FROM execution_history
                    WHERE user_id = ?
                    ORDER BY executed_at DESC
                    LIMIT ?
                    """,
                    (user_id, limit),
                )
                
                history = []
                for row in cursor:
                    history.append({
                        "task": row[0],
                        "agents": json.loads(row[1]),
                        "results": json.loads(row[2]),
                        "runtime_status": json.loads(row[3]),
                        "executed_at": row[4],
                        "session_id": row[5],
                    })
                
                return history
        except Exception as e:
            logger.error(f"Failed to get execution history: {e}")
            return []
    
    def store_timeline_event(
        self,
        user_id: str,
        event_type: str,
        event_data: dict,
        session_id: str | None = None,
    ) -> None:
        """Store a timeline event."""
        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.execute(
                    """
                    INSERT INTO timeline_events
                    (user_id, event_type, event_data, timestamp, session_id)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (
                        user_id,
                        event_type,
                        json.dumps(event_data),
                        datetime.now().isoformat(),
                        session_id,
                    ),
                )
                conn.commit()
                logger.info(f"Stored timeline event {event_type} for user {user_id}")
        except Exception as e:
            logger.error(f"Failed to store timeline event: {e}")
    
    def get_timeline_events(
        self,
        user_id: str,
        event_type: str | None = None,
        limit: int = 100,
    ) -> list[dict]:
        """Get timeline events for a user."""
        try:
            with sqlite3.connect(self.db_path) as conn:
                if event_type:
                    cursor = conn.execute(
                        """
                        SELECT event_type, event_data, timestamp, session_id
                        FROM timeline_events
                        WHERE user_id = ? AND event_type = ?
                        ORDER BY timestamp DESC
                        LIMIT ?
                        """,
                        (user_id, event_type, limit),
                    )
                else:
                    cursor = conn.execute(
                        """
                        SELECT event_type, event_data, timestamp, session_id
                        FROM timeline_events
                        WHERE user_id = ?
                        ORDER BY timestamp DESC
                        LIMIT ?
                        """,
                        (user_id, limit),
                    )
                
                events = []
                for row in cursor:
                    events.append({
                        "event_type": row[0],
                        "event_data": json.loads(row[1]),
                        "timestamp": row[2],
                        "session_id": row[3],
                    })
                
                return events
        except Exception as e:
            logger.error(f"Failed to get timeline events: {e}")
            return []
    
    def store_task_state(
        self,
        user_id: str,
        state_key: str,
        state_value: Any,
    ) -> None:
        """Store a task state value."""
        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.execute(
                    """
                    INSERT OR REPLACE INTO task_state
                    (user_id, state_key, state_value, updated_at)
                    VALUES (?, ?, ?, ?)
                    """,
                    (
                        user_id,
                        state_key,
                        json.dumps(state_value),
                        datetime.now().isoformat(),
                    ),
                )
                conn.commit()
                logger.info(f"Stored task state {state_key} for user {user_id}")
        except Exception as e:
            logger.error(f"Failed to store task state: {e}")
    
    def get_task_state(
        self,
        user_id: str,
        state_key: str,
        default: Any = None,
    ) -> Any:
        """Get a task state value."""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.execute(
                    """
                    SELECT state_value
                    FROM task_state
                    WHERE user_id = ? AND state_key = ?
                    """,
                    (user_id, state_key),
                )
                
                row = cursor.fetchone()
                if row:
                    return json.loads(row[0])
                return default
        except Exception as e:
            logger.error(f"Failed to get task state: {e}")
            return default
    
    def get_all_task_states(self, user_id: str) -> dict:
        """Get all task states for a user."""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.execute(
                    """
                    SELECT state_key, state_value
                    FROM task_state
                    WHERE user_id = ?
                    """,
                    (user_id,),
                )
                
                states = {}
                for row in cursor:
                    states[row[0]] = json.loads(row[1])
                
                return states
        except Exception as e:
            logger.error(f"Failed to get all task states: {e}")
            return {}
    
    def clear_user_data(self, user_id: str) -> None:
        """Clear all data for a user (e.g., account deletion)."""
        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.execute("DELETE FROM completed_actions WHERE user_id = ?", (user_id,))
                conn.execute("DELETE FROM execution_history WHERE user_id = ?", (user_id,))
                conn.execute("DELETE FROM timeline_events WHERE user_id = ?", (user_id,))
                conn.execute("DELETE FROM task_state WHERE user_id = ?", (user_id,))
                conn.commit()
                logger.info(f"Cleared all data for user {user_id}")
        except Exception as e:
            logger.error(f"Failed to clear user data: {e}")
    
    def get_user_stats(self, user_id: str) -> dict:
        """Get statistics for a user."""
        try:
            with sqlite3.connect(self.db_path) as conn:
                completed_count = conn.execute(
                    "SELECT COUNT(*) FROM completed_actions WHERE user_id = ?",
                    (user_id,),
                ).fetchone()[0]
                
                execution_count = conn.execute(
                    "SELECT COUNT(*) FROM execution_history WHERE user_id = ?",
                    (user_id,),
                ).fetchone()[0]
                
                timeline_count = conn.execute(
                    "SELECT COUNT(*) FROM timeline_events WHERE user_id = ?",
                    (user_id,),
                ).fetchone()[0]
                
                return {
                    "completed_actions": completed_count,
                    "execution_history": execution_count,
                    "timeline_events": timeline_count,
                }
        except Exception as e:
            logger.error(f"Failed to get user stats: {e}")
            return {}
    
    def cleanup_old_data(self, days: int = 90) -> None:
        """Clean up data older than specified days."""
        try:
            cutoff_date = (datetime.now() - timedelta(days=days)).isoformat()
            
            with sqlite3.connect(self.db_path) as conn:
                conn.execute(
                    "DELETE FROM completed_actions WHERE completed_at < ?",
                    (cutoff_date,),
                )
                conn.execute(
                    "DELETE FROM execution_history WHERE executed_at < ?",
                    (cutoff_date,),
                )
                conn.execute(
                    "DELETE FROM timeline_events WHERE timestamp < ?",
                    (cutoff_date,),
                )
                conn.commit()
                logger.info(f"Cleaned up data older than {days} days")
        except Exception as e:
            logger.error(f"Failed to cleanup old data: {e}")


# Global instance
persistent_task_state = PersistentTaskState()


def get_persistent_task_state() -> PersistentTaskState:
    """Get the global persistent task state instance."""
    return persistent_task_state


# Import timedelta for cleanup
from datetime import timedelta
