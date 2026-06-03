"""Dynamic reasoning and contextual recommendations for improved intelligence quality."""

from __future__ import annotations

import json
from datetime import datetime
from typing import Any

from app.core.logging_config import logger
from app.models.llm import LLMFactory


class DynamicReasoning:
    """Dynamic reasoning engine for contextual recommendations."""
    
    @staticmethod
    def analyze_user_patterns(user_id: str, execution_history: list) -> dict:
        """Analyze user patterns from execution history."""
        if not execution_history:
            return {"patterns": [], "insights": []}
        
        patterns = {
            "frequent_agents": {},
            "task_categories": {},
            "time_patterns": [],
            "budget_sensitivity": 0.0,
        }
        
        for exec_data in execution_history:
            data = exec_data.get("data", {})
            agents = data.get("agents", [])
            task = data.get("task", "").lower()
            timestamp = exec_data.get("timestamp", "")
            
            # Track agent usage
            for agent in agents:
                patterns["frequent_agents"][agent] = patterns["frequent_agents"].get(agent, 0) + 1
            
            # Track task categories
            if "housing" in task:
                patterns["task_categories"]["housing"] = patterns["task_categories"].get("housing", 0) + 1
            elif "career" in task or "internship" in task:
                patterns["task_categories"]["career"] = patterns["task_categories"].get("career", 0) + 1
            elif "budget" in task or "finance" in task:
                patterns["task_categories"]["finance"] = patterns["task_categories"].get("finance", 0) + 1
            elif "study" in task or "academic" in task:
                patterns["task_categories"]["academic"] = patterns["task_categories"].get("academic", 0) + 1
            
            # Track time patterns (simplified)
            if timestamp:
                try:
                    dt = datetime.fromisoformat(timestamp.replace("Z", "+00:00"))
                    hour = dt.hour
                    patterns["time_patterns"].append(hour)
                except Exception:
                    pass
        
        # Generate insights
        insights = []
        
        # Most used agent
        if patterns["frequent_agents"]:
            top_agent = max(patterns["frequent_agents"], key=patterns["frequent_agents"].get)
            insights.append({
                "type": "agent_preference",
                "message": f"You frequently use {top_agent} agent",
                "confidence": min(patterns["frequent_agents"][top_agent] / len(execution_history), 1.0),
            })
        
        # Primary interest area
        if patterns["task_categories"]:
            top_category = max(patterns["task_categories"], key=patterns["task_categories"].get)
            insights.append({
                "type": "interest_area",
                "message": f"Primary interest: {top_category}",
                "confidence": min(patterns["task_categories"][top_category] / len(execution_history), 1.0),
            })
        
        return {
            "patterns": patterns,
            "insights": insights,
        }
    
    @staticmethod
    def generate_contextual_recommendations(
        user_id: str,
        current_task: str,
        user_context: dict,
        execution_history: list,
    ) -> list[dict]:
        """Generate contextual recommendations based on user context and history."""
        recommendations = []
        
        # Analyze patterns
        pattern_analysis = DynamicReasoning.analyze_user_patterns(user_id, execution_history)
        
        # Budget-aware recommendations
        monthly_budget = user_context.get("monthly_budget", 0)
        if monthly_budget > 0:
            if "housing" in current_task.lower():
                recommendations.append({
                    "type": "budget_guidance",
                    "priority": "high",
                    "message": f"With ₹{monthly_budget:,.0f} monthly budget, consider hostels under ₹8,000 or shared apartments",
                    "actionable": True,
                })
            elif "travel" in current_task.lower():
                travel_budget = monthly_budget * 0.15
                recommendations.append({
                    "type": "budget_guidance",
                    "priority": "medium",
                    "message": f"Consider trips under ₹{travel_budget:,.0f} to stay within 15% of monthly budget",
                    "actionable": True,
                })
        
        # Location-aware recommendations
        city = user_context.get("city", "")
        university = user_context.get("university", "")
        if city and university:
            recommendations.append({
                "type": "location_context",
                "priority": "medium",
                "message": f"Results optimized for {university} in {city}",
                "actionable": False,
            })
        
        # Pattern-based recommendations
        for insight in pattern_analysis.get("insights", []):
            if insight["type"] == "agent_preference":
                recommendations.append({
                    "type": "personalized",
                    "priority": "low",
                    "message": f"Based on your history, you might also want to explore related services",
                    "actionable": False,
                })
        
        return recommendations
    
    @staticmethod
    def detect_contradictions(
        current_result: dict,
        previous_results: list,
    ) -> list[dict]:
        """Detect contradictions between current and previous results."""
        contradictions = []
        
        if not previous_results:
            return contradictions
        
        # Check budget contradictions
        current_budget = current_result.get("results", {}).get("finance", {}).get("budget_breakdown", {})
        for prev_result in previous_results:
            prev_budget = prev_result.get("results", {}).get("finance", {}).get("budget_breakdown", {})
            
            if current_budget and prev_budget:
                current_total = sum(current_budget.values()) if isinstance(current_budget, dict) else 0
                prev_total = sum(prev_budget.values()) if isinstance(prev_budget, dict) else 0
                
                if abs(current_total - prev_total) > prev_total * 0.3:  # 30% difference
                    contradictions.append({
                        "type": "budget_variance",
                        "severity": "medium",
                        "message": f"Budget allocation differs significantly from previous session",
                        "current": current_total,
                        "previous": prev_total,
                    })
        
        return contradictions
    
    @staticmethod
    def cross_agent_synthesis(
        agent_results: dict,
        user_context: dict,
    ) -> dict:
        """Synthesize insights across multiple agents for holistic recommendations."""
        synthesis = {
            "cross_agent_insights": [],
            "conflicts": [],
            "opportunities": [],
        }
        
        # Extract data from each agent
        finance_data = agent_results.get("finance", {}).get("data", {})
        housing_data = agent_results.get("housing", {}).get("data", {})
        career_data = agent_results.get("career", {}).get("data", {})
        
        monthly_budget = user_context.get("monthly_budget", 0)
        
        # Cross-agent analysis: Housing vs Finance
        if housing_data and finance_data:
            rent_estimate = housing_data.get("listings", [{}])[0].get("rent_inr", 0) if housing_data.get("listings") else 0
            if isinstance(rent_estimate, str):
                rent_estimate = 0
            
            if rent_estimate > 0 and monthly_budget > 0:
                rent_ratio = rent_estimate / monthly_budget
                if rent_ratio > 0.4:
                    synthesis["conflicts"].append({
                        "type": "budget_pressure",
                        "message": f"Housing rent (₹{rent_estimate}) is {rent_ratio*100:.0f}% of monthly budget",
                        "recommendation": "Consider shared accommodation or lower-cost options",
                    })
                elif rent_ratio < 0.2:
                    synthesis["opportunities"].append({
                        "type": "budget_headroom",
                        "message": f"Housing cost is low ({rent_ratio*100:.0f}% of budget)",
                        "recommendation": "Consider investing savings in skill development or emergency fund",
                    })
        
        # Cross-agent analysis: Career vs Academic
        if career_data and user_context.get("course"):
            internships = career_data.get("internships", [])
            if internships:
                synthesis["cross_agent_insights"].append({
                    "type": "career_academic_alignment",
                    "message": f"Found {len(internships)} internships relevant to your field",
                    "action": "Apply to top 2-3 internships this month",
                })
        
        return synthesis
    
    @staticmethod
    def generate_predictive_insights(
        user_id: str,
        user_context: dict,
        execution_history: list,
    ) -> list[dict]:
        """Generate predictive insights based on user behavior and context."""
        insights = []
        
        # Predict budget needs
        monthly_budget = user_context.get("monthly_budget", 0)
        if monthly_budget > 0:
            # Estimate annual savings potential
            estimated_savings = monthly_budget * 0.2 * 12  # 20% savings
            insights.append({
                "type": "financial_projection",
                "message": f"Potential annual savings: ₹{estimated_savings:,.0f} with 20% savings rate",
                "confidence": 0.7,
                "actionable": True,
            })
        
        # Predict skill development needs
        course = user_context.get("course", "")
        if course:
            insights.append({
                "type": "skill_development",
                "message": f"Consider building portfolio projects for {course} to enhance internship prospects",
                "confidence": 0.8,
                "actionable": True,
            })
        
        # Predict housing timing
        city = user_context.get("city", "")
        if city:
            insights.append({
                "type": "housing_advisory",
                "message": f"Start housing search 2-3 months before semester for {city}",
                "confidence": 0.9,
                "actionable": True,
            })
        
        return insights


# Global instance
dynamic_reasoning = DynamicReasoning()


def get_dynamic_reasoning() -> DynamicReasoning:
    """Get the global dynamic reasoning instance."""
    return dynamic_reasoning
