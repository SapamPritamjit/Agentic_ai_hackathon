"""Cross-agent negotiation layer for discussion, conflict resolution, and decision synthesis."""

from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from app.core.logging_config import logger

logger = logging.getLogger(__name__)


@dataclass
class AgentPosition:
    """Represents an agent's position in a negotiation."""
    agent_name: str
    agent_key: str
    position: dict
    confidence: float
    reasoning: str
    timestamp: str


@dataclass
class Conflict:
    """Represents a conflict between agent positions."""
    conflict_type: str
    agents_involved: list[str]
    description: str
    severity: float  # 0.0 to 1.0
    suggested_resolution: str | None = None


@dataclass
class NegotiationResult:
    """Represents the result of a negotiation."""
    final_decision: dict
    consensus_score: float
    conflicts_resolved: list[str]
    unresolved_conflicts: list[str]
    agent_contributions: dict[str, float]
    discussion_summary: str


class CrossAgentNegotiator:
    """Manages cross-agent negotiation and conflict resolution."""
    
    def __init__(self):
        self._negotiation_history: list[dict] = []
    
    async def negotiate(
        self,
        user_id: str,
        user_input: str,
        agent_results: dict[str, dict],
        context: dict,
    ) -> NegotiationResult:
        """Negotiate between multiple agents to reach a consensus."""
        try:
            # Extract agent positions
            positions = self._extract_positions(agent_results)
            
            # Detect conflicts
            conflicts = self._detect_conflicts(positions, context)
            
            # Resolve conflicts
            resolved_conflicts, unresolved_conflicts = await self._resolve_conflicts(
                conflicts, positions, context
            )
            
            # Synthesize weighted decision
            final_decision, contributions = self._synthesize_decision(
                positions, resolved_conflicts, context
            )
            
            # Calculate consensus score
            consensus_score = self._calculate_consensus(positions, resolved_conflicts)
            
            # Generate discussion summary
            discussion_summary = self._generate_summary(
                positions, conflicts, resolved_conflicts, final_decision
            )
            
            # Store in history
            self._store_negotiation(
                user_id,
                user_input,
                positions,
                conflicts,
                final_decision,
                consensus_score,
            )
            
            return NegotiationResult(
                final_decision=final_decision,
                consensus_score=consensus_score,
                conflicts_resolved=[c.description for c in resolved_conflicts],
                unresolved_conflicts=[c.description for c in unresolved_conflicts],
                agent_contributions=contributions,
                discussion_summary=discussion_summary,
            )
        except Exception as e:
            logger.error(f"Negotiation failed: {e}")
            # Fallback: return weighted average of positions
            return self._fallback_negotiation(agent_results)
    
    def _extract_positions(self, agent_results: dict[str, dict]) -> list[AgentPosition]:
        """Extract positions from agent results."""
        positions = []
        for agent_key, result in agent_results.items():
            if result.get("status") == "success":
                positions.append(AgentPosition(
                    agent_name=result.get("agent", agent_key),
                    agent_key=agent_key,
                    position=result.get("data", {}),
                    confidence=0.8,  # Default confidence
                    reasoning=f"Agent {agent_key} provided successful result",
                    timestamp=datetime.now().isoformat(),
                ))
        return positions
    
    def _detect_conflicts(
        self,
        positions: list[AgentPosition],
        context: dict,
    ) -> list[Conflict]:
        """Detect conflicts between agent positions."""
        conflicts = []
        
        if len(positions) < 2:
            return conflicts
        
        # Check for budget conflicts
        budgets = []
        for pos in positions:
            if "budget_inr" in pos.position:
                budgets.append((pos.agent_name, pos.position["budget_inr"]))
        
        if len(budgets) > 1:
            budget_values = [b[1] for b in budgets]
            if max(budget_values) - min(budget_values) > 5000:
                conflicts.append(Conflict(
                    conflict_type="budget_mismatch",
                    agents_involved=[b[0] for b in budgets],
                    description=f"Budget recommendations vary: {budget_values}",
                    severity=0.6,
                    suggested_resolution="Use weighted average based on agent confidence",
                ))
        
        # Check for location conflicts
        locations = []
        for pos in positions:
            if "location" in pos.position or "city" in pos.position:
                loc = pos.position.get("location", pos.position.get("city", ""))
                if loc:
                    locations.append((pos.agent_name, loc))
        
        if len(locations) > 1:
            unique_locations = set(l[1] for l in locations)
            if len(unique_locations) > 1:
                conflicts.append(Conflict(
                    conflict_type="location_mismatch",
                    agents_involved=[l[0] for l in locations],
                    description=f"Location recommendations vary: {list(unique_locations)}",
                    severity=0.8,
                    suggested_resolution="Prioritize user's profile city",
                ))
        
        # Check for timing conflicts
        deadlines = []
        for pos in positions:
            if "deadline" in pos.position:
                deadlines.append((pos.agent_name, pos.position["deadline"]))
        
        if len(deadlines) > 1:
            conflicts.append(Conflict(
                conflict_type="deadline_mismatch",
                agents_involved=[d[0] for d in deadlines],
                description=f"Deadline recommendations vary: {[d[1] for d in deadlines]}",
                severity=0.4,
                suggested_resolution="Use earliest deadline for safety",
            ))
        
        return conflicts
    
    async def _resolve_conflicts(
        self,
        conflicts: list[Conflict],
        positions: list[AgentPosition],
        context: dict,
    ) -> tuple[list[Conflict], list[Conflict]]:
        """Resolve conflicts between agent positions."""
        resolved = []
        unresolved = []
        
        for conflict in conflicts:
            if conflict.conflict_type == "budget_mismatch":
                # Use weighted average
                budgets = []
                for pos in positions:
                    if "budget_inr" in pos.position:
                        budgets.append(pos.position["budget_inr"] * pos.confidence)
                
                if budgets:
                    avg_budget = sum(budgets) / len(budgets)
                    conflict.suggested_resolution = f"Use weighted average budget: ₹{int(avg_budget)}"
                    resolved.append(conflict)
                else:
                    unresolved.append(conflict)
            
            elif conflict.conflict_type == "location_mismatch":
                # Prioritize user's profile city
                user_city = context.get("city", "")
                if user_city:
                    conflict.suggested_resolution = f"Use user's profile city: {user_city}"
                    resolved.append(conflict)
                else:
                    unresolved.append(conflict)
            
            elif conflict.conflict_type == "deadline_mismatch":
                # Use earliest deadline
                deadlines = []
                for pos in positions:
                    if "deadline" in pos.position:
                        deadlines.append(pos.position["deadline"])
                
                if deadlines:
                    conflict.suggested_resolution = f"Use earliest deadline: {min(deadlines)}"
                    resolved.append(conflict)
                else:
                    unresolved.append(conflict)
            
            else:
                unresolved.append(conflict)
        
        return resolved, unresolved
    
    def _synthesize_decision(
        self,
        positions: list[AgentPosition],
        resolved_conflicts: list[Conflict],
        context: dict,
    ) -> tuple[dict, dict[str, float]]:
        """Synthesize a weighted decision from agent positions."""
        if not positions:
            return {}, {}
        
        # Calculate contributions based on confidence
        total_confidence = sum(pos.confidence for pos in positions)
        contributions = {
            pos.agent_key: pos.confidence / total_confidence
            for pos in positions
        }
        
        # Merge positions with weighted contributions
        final_decision = {}
        
        # Merge all keys from all positions
        all_keys = set()
        for pos in positions:
            all_keys.update(pos.position.keys())
        
        for key in all_keys:
            values = []
            weights = []
            
            for pos in positions:
                if key in pos.position:
                    values.append(pos.position[key])
                    weights.append(contributions[pos.agent_key])
            
            if values:
                # For numeric values, use weighted average
                if all(isinstance(v, (int, float)) for v in values):
                    weighted_sum = sum(v * w for v, w in zip(values, weights))
                    final_decision[key] = weighted_sum
                # For string values, use the one with highest weight
                elif all(isinstance(v, str) for v in values):
                    max_weight_idx = max(range(len(weights)), key=lambda i: weights[i])
                    final_decision[key] = values[max_weight_idx]
                # For lists, merge with priority to highest weight
                elif all(isinstance(v, list) for v in values):
                    max_weight_idx = max(range(len(weights)), key=lambda i: weights[i])
                    final_decision[key] = values[max_weight_idx]
                else:
                    # Mixed types, use highest weight
                    max_weight_idx = max(range(len(weights)), key=lambda i: weights[i])
                    final_decision[key] = values[max_weight_idx]
        
        # Apply conflict resolutions
        for conflict in resolved_conflicts:
            if conflict.conflict_type == "budget_mismatch" and "budget_inr" in final_decision:
                # Extract budget from resolution
                if "weighted average budget" in conflict.suggested_resolution:
                    try:
                        budget_str = conflict.suggested_resolution.split("₹")[1].strip()
                        final_decision["budget_inr"] = int(budget_str)
                    except (IndexError, ValueError):
                        pass
            elif conflict.conflict_type == "location_mismatch" and "location" in final_decision:
                if "user's profile city" in conflict.suggested_resolution:
                    try:
                        location_str = conflict.suggested_resolution.split(":")[1].strip()
                        final_decision["location"] = location_str
                    except (IndexError, ValueError):
                        pass
            elif conflict.conflict_type == "deadline_mismatch" and "deadline" in final_decision:
                if "earliest deadline" in conflict.suggested_resolution:
                    try:
                        deadline_str = conflict.suggested_resolution.split(":")[1].strip()
                        final_decision["deadline"] = deadline_str
                    except (IndexError, ValueError):
                        pass
        
        return final_decision, contributions
    
    def _calculate_consensus(
        self,
        positions: list[AgentPosition],
        resolved_conflicts: list[Conflict],
    ) -> float:
        """Calculate consensus score (0.0 to 1.0)."""
        if not positions:
            return 0.0
        
        # Base score from agreement
        base_score = 1.0
        
        # Reduce based on unresolved conflicts
        unresolved_count = len([c for c in resolved_conflicts if not c.suggested_resolution])
        base_score -= 0.2 * unresolved_count
        
        # Increase based on resolved conflicts
        resolved_count = len([c for c in resolved_conflicts if c.suggested_resolution])
        base_score += 0.1 * resolved_count
        
        # Normalize to 0.0-1.0
        return max(0.0, min(1.0, base_score))
    
    def _generate_summary(
        self,
        positions: list[AgentPosition],
        conflicts: list[Conflict],
        resolved_conflicts: list[Conflict],
        final_decision: dict,
    ) -> str:
        """Generate a discussion summary."""
        summary_parts = []
        
        summary_parts.append(f"Negotiation involved {len(positions)} agents.")
        
        if conflicts:
            summary_parts.append(f"Detected {len(conflicts)} conflicts.")
            summary_parts.append(f"Resolved {len(resolved_conflicts)} conflicts.")
        
        if final_decision:
            summary_parts.append("Final decision synthesized from weighted agent contributions.")
        
        return " ".join(summary_parts)
    
    def _store_negotiation(
        self,
        user_id: str,
        user_input: str,
        positions: list[AgentPosition],
        conflicts: list[Conflict],
        final_decision: dict,
        consensus_score: float,
    ) -> None:
        """Store negotiation in history."""
        self._negotiation_history.append({
            "user_id": user_id,
            "user_input": user_input,
            "positions": [p.__dict__ for p in positions],
            "conflicts": [c.__dict__ for c in conflicts],
            "final_decision": final_decision,
            "consensus_score": consensus_score,
            "timestamp": datetime.now().isoformat(),
        })
        
        # Keep only last 100 negotiations
        if len(self._negotiation_history) > 100:
            self._negotiation_history = self._negotiation_history[-100:]
    
    def _fallback_negotiation(self, agent_results: dict[str, dict]) -> NegotiationResult:
        """Fallback negotiation when main process fails."""
        # Simply merge all successful results
        merged = {}
        contributions = {}
        
        for agent_key, result in agent_results.items():
            if result.get("status") == "success":
                data = result.get("data", {})
                merged.update(data)
                contributions[agent_key] = 1.0 / len(agent_results)
        
        return NegotiationResult(
            final_decision=merged,
            consensus_score=0.5,
            conflicts_resolved=[],
            unresolved_conflicts=[],
            agent_contributions=contributions,
            discussion_summary="Fallback: merged all successful agent results.",
        )
    
    def get_negotiation_history(self, user_id: str, limit: int = 10) -> list[dict]:
        """Get negotiation history for a user."""
        return [
            n for n in self._negotiation_history
            if n.get("user_id") == user_id
        ][-limit:]


# Global instance
cross_agent_negotiator = CrossAgentNegotiator()


def get_cross_agent_negotiator() -> CrossAgentNegotiator:
    """Get the global cross-agent negotiator instance."""
    return cross_agent_negotiator
