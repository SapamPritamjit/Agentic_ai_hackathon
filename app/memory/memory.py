"""
Dual-layer memory for CampusOS:
1. WORKING MEMORY (fast, current session) — ChromaDB collection "working"
2. LONG-TERM MEMORY (archive, on-demand) — ChromaDB collection "archive"
3. EXECUTION HISTORY (session continuity) — ChromaDB collection "execution"
4. SHARED AGENT MEMORY (cross-agent context) — ChromaDB collection "shared"
"""

import chromadb
from datetime import datetime
import json
import logging
import warnings

from app.core.config import get_settings
from app.services.logging_stabilization import log_with_aggregation

# Disable ChromaDB telemetry
import chromadb.config
chromadb.config.Settings(anonymized_telemetry=False)

# Suppress ChromaDB PostHog telemetry errors
logging.getLogger("chromadb.telemetry.product.posthog").setLevel(logging.CRITICAL)

# Suppress ChromaDB duplicate ID warnings
logging.getLogger("chromadb.segment.impl.vector.local_persistent_hnsw").setLevel(logging.ERROR)
logging.getLogger("chromadb.segment.impl.metadata.sqlite").setLevel(logging.ERROR)

logger = logging.getLogger(__name__)

class MemoryLayer:
    def __init__(self):
        try:
            self.client = chromadb.PersistentClient(
                path=get_settings().chroma_path,
            )
            # Working memory: current assignments, today's tasks, active context
            self.working = self.client.get_or_create_collection("working_memory")
            # Long-term memory: semester history, past courses, old budgets
            self.archive = self.client.get_or_create_collection("archive_memory")
            # Execution history: session continuity, execution tracking
            self.execution = self.client.get_or_create_collection("execution_history")
            # Shared agent memory: cross-agent context, planning
            self.shared = self.client.get_or_create_collection("shared_agent_memory")
        except Exception as e:
            log_with_aggregation("error", f"Failed to initialize ChromaDB client: {e}", "chromadb_init")
            # Fallback to in-memory storage
            self.working = None
            self.archive = None
            self.execution = None
            self.shared = None
            logger.warning("Using in-memory fallback for ChromaDB")

    def store(self, user_id: str, key: str, data: dict):
        """
        Compatibility wrapper for orchestrator/frontend.
        Stores data in working memory.
        """
        self.store_working(user_id, key, data)
    
    def get(self, user_id: str, key: str):
        return self.get_working(user_id, key)
    
    # ============================================================
    # WORKING MEMORY (Fast access, current session only)
    # ============================================================
    
    def store_working(self, user_id: str, key: str, data: dict) -> None:
        if self.working is None:
            log_with_aggregation("warning", "ChromaDB not available, skipping store_working", "chromadb_unavailable")
            return
        try:
            self.working.add(
                documents=[json.dumps(data)],
                metadatas=[{"user_id": user_id, "key": key, "timestamp": datetime.now().isoformat()}],
                ids=[f"{user_id}_{key}"],
            )
        except Exception as e:
            log_with_aggregation("error", f"store_working failed: {e}", "store_working_error")
    
    def get_working(self, user_id: str, key: str) -> dict:
        """Retrieve current session data."""
        if self.working is None:
            log_with_aggregation("warning", "ChromaDB not available, returning empty dict", "chromadb_unavailable")
            return {}
        try:
            result = self.working.get(ids=[f"{user_id}_{key}"])
            if result["documents"]:
                return json.loads(result["documents"][0])
            return {}
        except Exception as e:
            log_with_aggregation("error", f"Failed to get working memory: {e}", "get_working_error")
            return {}
    
    def get_all_working(self, user_id: str) -> dict:
        """Get all working memory items for a user."""
        if self.working is None:
            log_with_aggregation("warning", "ChromaDB not available, returning empty dict", "chromadb_unavailable")
            return {}
        try:
            results = self.working.get(where={"user_id": user_id})
            data = {}
            for doc, meta in zip(results.get("documents", []), results.get("metadatas", [])):
                data[meta.get("key", "unknown")] = json.loads(doc)
            return data
        except Exception as e:
            log_with_aggregation("error", f"Failed to get all working memory: {e}", "get_all_working_error")
            return {}
    
    def clear_working(self, user_id: str):
        """Clear working memory (e.g., when semester ends)."""
        if self.working is None:
            log_with_aggregation("warning", "ChromaDB not available, skipping clear_working", "chromadb_unavailable")
            return
        try:
            results = self.working.get(where={"user_id": user_id})
            for doc_id in results.get("ids", []):
                self.working.delete(ids=[doc_id])
        except Exception as e:
            log_with_aggregation("error", f"Failed to clear working memory: {e}", "clear_working_error")
    
    def archive_working(self, user_id: str):
        """Move working memory to archive (e.g., semester complete)."""
        if self.working is None or self.archive is None:
            log_with_aggregation("warning", "ChromaDB not available, skipping archive_working", "chromadb_unavailable")
            return
        try:
            results = self.working.get(where={"user_id": user_id})
            for doc, meta, doc_id in zip(
                results.get("documents", []),
                results.get("metadatas", []),
                results.get("ids", [])
            ):
                archive_id = f"archived_{doc_id}_{datetime.now().strftime('%Y%m%d')}"
                self.archive.add(
                    documents=[doc],
                    metadatas=[{**meta, "archived_at": datetime.now().isoformat()}],
                    ids=[archive_id]
                )
            self.clear_working(user_id)
        except Exception as e:
            log_with_aggregation("error", f"Failed to archive working memory: {e}", "archive_working_error")
    
    # ============================================================
    # LONG-TERM MEMORY (Archive, on-demand access)
    # ============================================================
    
    def store_archive(self, user_id: str, key: str, data: dict):
        """Store permanent data — completed courses, past budgets."""
        if self.archive is None:
            log_with_aggregation("warning", "ChromaDB not available, skipping store_archive", "chromadb_unavailable")
            return
        try:
            doc_id = f"{user_id}_{key}_{datetime.now().strftime('%Y%m%d%H%M%S')}"
            self.archive.add(
                documents=[json.dumps(data)],
                metadatas=[{
                    "user_id": user_id,
                    "key": key,
                    "stored_at": datetime.now().isoformat()
                }],
                ids=[doc_id]
            )
        except Exception as e:
            log_with_aggregation("error", f"Failed to store archive: {e}", "store_archive_error")
    
    def search_archive(self, user_id: str, query: str, limit: int = 5) -> list:
        """Search long-term memory by query (semantic search via embeddings)."""
        if self.archive is None:
            log_with_aggregation("warning", "ChromaDB not available, returning empty list", "chromadb_unavailable")
            return []
        try:
            results = self.archive.query(
                query_texts=[query],
                where={"user_id": user_id},
                n_results=limit
            )
            return [
                json.loads(doc) 
                for doc in results.get("documents", [[]])[0]
            ]
        except Exception as e:
            log_with_aggregation("error", f"Failed to search archive: {e}", "search_archive_error")
            return []
    
    def get_archive_by_key(self, user_id: str, key: str, limit: int = 10) -> list:
        """Get archived items by key (e.g., 'budget', 'course')."""
        if self.archive is None:
            log_with_aggregation("warning", "ChromaDB not available, returning empty list", "chromadb_unavailable")
            return []
        try:
            results = self.archive.get(
                where={"user_id": user_id, "key": key},
                limit=limit
            )
            return [json.loads(doc) for doc in results.get("documents", [])]
        except Exception as e:
            log_with_aggregation("error", f"Failed to get archive by key: {e}", "get_archive_by_key_error")
            return []
    
    # ============================================================
    # EXECUTION HISTORY (Session continuity)
    # ============================================================
    
    def log_execution(self, user_id: str, task: str, agents: list, results: dict, runtime_status: dict):
        """Log execution with runtime status for session continuity."""
        if self.execution is None:
            log_with_aggregation("warning", "ChromaDB not available, skipping log_execution", "chromadb_unavailable")
            return
        try:
            execution_id = f"exec_{user_id}_{datetime.now().strftime('%Y%m%d%H%M%S')}"
            self.execution.add(
                documents=[json.dumps({
                    "task": task,
                    "agents": agents,
                    "results": results,
                    "runtime_status": runtime_status,
                })],
                metadatas=[{
                    "user_id": user_id,
                    "execution_id": execution_id,
                    "timestamp": datetime.now().isoformat(),
                    "agent_count": len(agents),
                    "data_source": runtime_status.get("data_source", "unknown"),
                }],
                ids=[execution_id]
            )
        except Exception as e:
            log_with_aggregation("error", f"Failed to log execution: {e}", "log_execution_error")
    
    def get_execution_history(self, user_id: str, limit: int = 10) -> list:
        """Get recent execution history for session continuity."""
        if self.execution is None:
            log_with_aggregation("warning", "ChromaDB not available, returning empty list", "chromadb_unavailable")
            return []
        try:
            results = self.execution.get(
                where={"user_id": user_id},
                limit=limit
            )
            executions = []
            for doc, meta in zip(results.get("documents", []), results.get("metadatas", [])):
                executions.append({
                    "execution_id": meta.get("execution_id"),
                    "data": json.loads(doc),
                    "timestamp": meta.get("timestamp"),
                    "agent_count": meta.get("agent_count"),
                })
            # Sort by timestamp, return most recent
            executions.sort(key=lambda x: x["timestamp"], reverse=True)
            return executions[:limit]
        except Exception as e:
            log_with_aggregation("error", f"Failed to get execution history: {e}", "get_execution_history_error")
            return []
    
    def get_last_execution(self, user_id: str) -> dict:
        """Get the most recent execution for continuity."""
        history = self.get_execution_history(user_id, limit=1)
        return history[0] if history else {}
    
    # ============================================================
    # SHARED AGENT MEMORY (Cross-agent context)
    # ============================================================
    
    def store_shared_context(self, user_id: str, agent: str, context_key: str, data: dict):
        """Store shared context for cross-agent collaboration."""
        if self.shared is None:
            log_with_aggregation("warning", "ChromaDB not available, skipping store_shared_context", "chromadb_unavailable")
            return
        try:
            doc_id = f"shared_{user_id}_{agent}_{context_key}"
            self.shared.upsert(
                documents=[json.dumps(data)],
                metadatas=[{
                    "user_id": user_id,
                    "agent": agent,
                    "context_key": context_key,
                    "updated_at": datetime.now().isoformat()
                }],
                ids=[doc_id]
            )
        except Exception as e:
            log_with_aggregation("error", f"Failed to store shared context: {e}", "store_shared_context_error")
    
    def get_shared_context(self, user_id: str, context_key: str) -> dict:
        """Get shared context across agents."""
        if self.shared is None:
            log_with_aggregation("warning", "ChromaDB not available, returning empty dict", "chromadb_unavailable")
            return {}
        try:
            results = self.shared.get(
                where={"user_id": user_id, "context_key": context_key}
            )
            if results.get("documents"):
                return json.loads(results["documents"][0])
            return {}
        except Exception as e:
            log_with_aggregation("error", f"Failed to get shared context: {e}", "get_shared_context_error")
            return {}
    
    def get_all_shared_context(self, user_id: str) -> dict:
        """Get all shared context for a user."""
        if self.shared is None:
            log_with_aggregation("warning", "ChromaDB not available, returning empty dict", "chromadb_unavailable")
            return {}
        try:
            results = self.shared.get(where={"user_id": user_id})
            context = {}
            for doc, meta in zip(results.get("documents", []), results.get("metadatas", [])):
                key = f"{meta.get('agent', 'unknown')}_{meta.get('context_key', 'unknown')}"
                context[key] = json.loads(doc)
            return context
        except Exception as e:
            log_with_aggregation("error", f"Failed to get all shared context: {e}", "get_all_shared_context_error")
            return {}
    
    # ============================================================
    # USER PROFILE (Stays in working memory for fast access)
    # ============================================================
    
    def store_user_profile(self, user_id: str, profile: dict):
        """Store user profile in working memory."""
        self.store_working(user_id, "user_profile", profile)
    
    def get_user_profile(self, user_id: str) -> dict:
        """Get user profile from working memory."""
        return self.get_working(user_id, "user_profile")
    
    # ============================================================
    # AGENT INTERACTION LOG (Working memory, lightweight)
    # ============================================================
    
    def log_interaction(self, user_id: str, agent: str, input_text: str, output_text: str):
        """Log agent interaction to working memory (not archive)."""
        key = f"interaction_{agent}_{datetime.now().strftime('%Y%m%d%H%M%S')}"
        self.store_working(user_id, key, {
            "agent": agent,
            "input": input_text[:500],
            "output": output_text[:500],
            "timestamp": datetime.now().isoformat()
        })
    
    def get_recent_interactions(self, user_id: str, limit: int = 5) -> list:
        """Get recent interactions from working memory only."""
        if self.working is None:
            log_with_aggregation("warning", "ChromaDB not available, returning empty list", "chromadb_unavailable")
            return []
        try:
            results = self.working.get(where={"user_id": user_id})
            interactions = []
            for doc, meta in zip(results.get("documents", []), results.get("metadatas", [])):
                if "interaction_" in meta.get("key", ""):
                    interactions.append({
                        "key": meta.get("key"),
                        "data": json.loads(doc),
                        "updated_at": meta.get("updated_at") or meta.get("timestamp", "")
                    })
            # Sort by timestamp, return most recent (handle None values)
            interactions.sort(key=lambda x: x["updated_at"] or "", reverse=True)
            return interactions[:limit]
        except Exception as e:
            log_with_aggregation("error", f"Failed to get recent interactions: {e}", "get_recent_interactions_error")
            return []
    
    # ============================================================
    # CONTEXT BUILDER (Uses working memory ONLY for speed)
    # ============================================================
    
    def get_context_for_agent(self, user_id: str) -> str:
        """
        Build context from working memory only.
        Archive is NOT loaded unless explicitly requested via search_archive().
        This keeps agent calls fast and token-efficient.
        """
        profile = self.get_user_profile(user_id)
        interactions = self.get_recent_interactions(user_id, limit=3)
        shared_context = self.get_all_shared_context(user_id)

        context = "--- CAMPUSOS USER CONTEXT (MANDATORY — use for all recommendations) ---\n"
        try:
            from app.core.user_context import get_user_context
            ctx = get_user_context(user_id)
            context += ctx.to_prompt_block() + "\n"
            context += (
                f"RULE: All housing/career/scholarships/travel must target "
                f"city={ctx.city}, university={ctx.university}, budget=₹{int(ctx.monthly_budget)}.\n\n"
            )
        except Exception:
            pass

        context += "--- CURRENT SESSION CONTEXT ---\n"
        if profile:
            context += f"Profile: {json.dumps(profile, indent=2)}\n"
        if interactions:
            context += "Recent actions:\n"
            for i in interactions:
                data = i["data"]
                context += f"- [{data.get('agent', '?')}] {data.get('input', '')[:100]}\n"
        
        if shared_context:
            context += "\n--- SHARED AGENT CONTEXT ---\n"
            for key, data in shared_context.items():
                context += f"- {key}: {json.dumps(data)[:150]}\n"
        
        return context
    
    def get_full_context(self, user_id: str, archive_query: str = None) -> str:
        """
        Deep context: working memory + archive search.
        Use only when historical data is needed (expensive call).
        """
        context = self.get_context_for_agent(user_id)
        
        if archive_query:
            archive_results = self.search_archive(user_id, archive_query, limit=3)
            if archive_results:
                context += "\n--- ARCHIVED DATA ---\n"
                for item in archive_results:
                    context += f"- {json.dumps(item)[:200]}\n"
        
        return context
    


# Singleton
memory = MemoryLayer()