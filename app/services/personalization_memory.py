"""Personalization memory layer for tracking preferences and adaptive recommendations."""

from __future__ import annotations

import json
import logging
from datetime import datetime
from typing import Any

from app.memory.memory import memory

logger = logging.getLogger(__name__)


class PersonalizationMemory:
    """Personalization memory for tracking user preferences and adaptive recommendations."""
    
    def __init__(self):
        self._memory = memory
    
    def store_preference(
        self,
        user_id: str,
        preference_key: str,
        preference_value: Any,
        confidence: float = 1.0,
    ) -> None:
        """Store a user preference with confidence score."""
        try:
            preferences = self._memory.get_working(user_id, "preferences")
            if not preferences:
                preferences = {}
            
            preferences[preference_key] = {
                "value": preference_value,
                "confidence": confidence,
                "updated_at": datetime.now().isoformat(),
                "access_count": preferences.get(preference_key, {}).get("access_count", 0) + 1,
            }
            
            self._memory.store_working(user_id, "preferences", preferences)
            logger.info(f"Stored preference {preference_key} for user {user_id}")
        except Exception as e:
            logger.error(f"Failed to store preference: {e}")
    
    def get_preference(self, user_id: str, preference_key: str, default: Any = None) -> Any:
        """Get a user preference."""
        try:
            preferences = self._memory.get_working(user_id, "preferences")
            if preferences and preference_key in preferences:
                pref = preferences[preference_key]
                # Increment access count
                pref["access_count"] = pref.get("access_count", 0) + 1
                self._memory.store_working(user_id, "preferences", preferences)
                return pref.get("value", default)
            return default
        except Exception as e:
            logger.error(f"Failed to get preference: {e}")
            return default
    
    def get_all_preferences(self, user_id: str) -> dict:
        """Get all user preferences."""
        try:
            preferences = self._memory.get_working(user_id, "preferences")
            return preferences or {}
        except Exception as e:
            logger.error(f"Failed to get all preferences: {e}")
            return {}
    
    def store_embedding(
        self,
        user_id: str,
        content_type: str,
        content_id: str,
        embedding: list[float],
        metadata: dict | None = None,
    ) -> None:
        """Store an embedding for personalization."""
        try:
            embeddings = self._memory.get_working(user_id, "embeddings")
            if not embeddings:
                embeddings = {}
            
            if content_type not in embeddings:
                embeddings[content_type] = {}
            
            embeddings[content_type][content_id] = {
                "embedding": embedding,
                "metadata": metadata or {},
                "created_at": datetime.now().isoformat(),
            }
            
            self._memory.store_working(user_id, "embeddings", embeddings)
            logger.info(f"Stored embedding for {content_type}:{content_id}")
        except Exception as e:
            logger.error(f"Failed to store embedding: {e}")
    
    def get_embedding(
        self,
        user_id: str,
        content_type: str,
        content_id: str,
    ) -> list[float] | None:
        """Get an embedding."""
        try:
            embeddings = self._memory.get_working(user_id, "embeddings")
            if embeddings and content_type in embeddings and content_id in embeddings[content_type]:
                return embeddings[content_type][content_id].get("embedding")
            return None
        except Exception as e:
            logger.error(f"Failed to get embedding: {e}")
            return None
    
    def store_interaction_pattern(
        self,
        user_id: str,
        interaction_type: str,
        context: dict,
        outcome: str,
    ) -> None:
        """Store an interaction pattern for learning."""
        try:
            patterns = self._memory.get_working(user_id, "interaction_patterns")
            if not patterns:
                patterns = {}
            
            if interaction_type not in patterns:
                patterns[interaction_type] = {
                    "count": 0,
                    "outcomes": {},
                    "contexts": [],
                }
            
            patterns[interaction_type]["count"] += 1
            patterns[interaction_type]["outcomes"][outcome] = patterns[interaction_type]["outcomes"].get(outcome, 0) + 1
            patterns[interaction_type]["contexts"].append({
                "context": context,
                "outcome": outcome,
                "timestamp": datetime.now().isoformat(),
            })
            
            # Keep only last 50 contexts per pattern
            if len(patterns[interaction_type]["contexts"]) > 50:
                patterns[interaction_type]["contexts"] = patterns[interaction_type]["contexts"][-50:]
            
            self._memory.store_working(user_id, "interaction_patterns", patterns)
            logger.info(f"Stored interaction pattern {interaction_type} for user {user_id}")
        except Exception as e:
            logger.error(f"Failed to store interaction pattern: {e}")
    
    def get_interaction_pattern(self, user_id: str, interaction_type: str) -> dict:
        """Get interaction pattern statistics."""
        try:
            patterns = self._memory.get_working(user_id, "interaction_patterns")
            if patterns and interaction_type in patterns:
                return patterns[interaction_type]
            return {}
        except Exception as e:
            logger.error(f"Failed to get interaction pattern: {e}")
            return {}
    
    def get_adaptive_recommendation(
        self,
        user_id: str,
        recommendation_type: str,
        context: dict,
    ) -> dict:
        """Generate adaptive recommendation based on user patterns."""
        try:
            preferences = self.get_all_preferences(user_id)
            patterns = self._memory.get_working(user_id, "interaction_patterns") or {}
            
            recommendation = {
                "type": recommendation_type,
                "context": context,
                "preferences_used": [],
                "patterns_used": [],
                "confidence": 0.5,
            }
            
            # Apply preferences
            if preferences:
                for key, value in preferences.items():
                    if key in context or recommendation_type in key:
                        recommendation["preferences_used"].append(key)
                        recommendation["confidence"] += 0.1 * value.get("confidence", 1.0)
            
            # Apply patterns
            if patterns and recommendation_type in patterns:
                pattern = patterns[recommendation_type]
                recommendation["patterns_used"].append(recommendation_type)
                positive_outcomes = sum(
                    count for outcome, count in pattern["outcomes"].items()
                    if "success" in outcome or "positive" in outcome
                )
                total = pattern["count"]
                if total > 0:
                    recommendation["confidence"] += 0.2 * (positive_outcomes / total)
            
            # Cap confidence at 1.0
            recommendation["confidence"] = min(1.0, recommendation["confidence"])
            
            return recommendation
        except Exception as e:
            logger.error(f"Failed to generate adaptive recommendation: {e}")
            return {
                "type": recommendation_type,
                "context": context,
                "confidence": 0.3,
                "error": str(e),
            }
    
    def store_session_summary(
        self,
        user_id: str,
        session_data: dict,
    ) -> None:
        """Store session summary for cross-session continuity."""
        try:
            summaries = self._memory.get_working(user_id, "session_summaries")
            if not summaries:
                summaries = []
            
            summary = {
                "session_data": session_data,
                "timestamp": datetime.now().isoformat(),
            }
            
            summaries.append(summary)
            
            # Keep only last 10 sessions
            if len(summaries) > 10:
                summaries = summaries[-10:]
            
            self._memory.store_working(user_id, "session_summaries", summaries)
            logger.info(f"Stored session summary for user {user_id}")
        except Exception as e:
            logger.error(f"Failed to store session summary: {e}")
    
    def get_session_summaries(self, user_id: str, limit: int = 5) -> list[dict]:
        """Get recent session summaries."""
        try:
            summaries = self._memory.get_working(user_id, "session_summaries")
            if summaries:
                return summaries[-limit:]
            return []
        except Exception as e:
            logger.error(f"Failed to get session summaries: {e}")
            return []
    
    def get_cross_session_context(self, user_id: str) -> dict:
        """Get cross-session context for continuity."""
        try:
            preferences = self.get_all_preferences(user_id)
            patterns = self._memory.get_working(user_id, "interaction_patterns") or {}
            summaries = self.get_session_summaries(user_id, limit=3)
            
            return {
                "preferences": preferences,
                "patterns": patterns,
                "recent_sessions": summaries,
                "last_updated": datetime.now().isoformat(),
            }
        except Exception as e:
            logger.error(f"Failed to get cross-session context: {e}")
            return {}
    
    def archive_personalization_data(self, user_id: str) -> None:
        """Archive personalization data for long-term storage."""
        try:
            preferences = self.get_all_preferences(user_id)
            patterns = self._memory.get_working(user_id, "interaction_patterns") or {}
            summaries = self.get_session_summaries(user_id)
            
            archive_data = {
                "preferences": preferences,
                "patterns": patterns,
                "session_summaries": summaries,
                "archived_at": datetime.now().isoformat(),
            }
            
            self._memory.store_archive(user_id, "personalization_data", archive_data)
            logger.info(f"Archived personalization data for user {user_id}")
        except Exception as e:
            logger.error(f"Failed to archive personalization data: {e}")
    
    def clear_personalization_data(self, user_id: str) -> None:
        """Clear personalization data (e.g., user reset)."""
        try:
            self._memory.store_working(user_id, "preferences", {})
            self._memory.store_working(user_id, "embeddings", {})
            self._memory.store_working(user_id, "interaction_patterns", {})
            self._memory.store_working(user_id, "session_summaries", [])
            logger.info(f"Cleared personalization data for user {user_id}")
        except Exception as e:
            logger.error(f"Failed to clear personalization data: {e}")


# Global instance
personalization_memory = PersonalizationMemory()


def get_personalization_memory() -> PersonalizationMemory:
    """Get the global personalization memory instance."""
    return personalization_memory
