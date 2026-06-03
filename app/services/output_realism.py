"""Output realism service for dynamic variation, grounded recommendations, contextual citations, and confidence indicators."""

from __future__ import annotations

import hashlib
import logging
import random
from datetime import datetime
from typing import Any

from app.core.logging_config import logger

logger = logging.getLogger(__name__)


class OutputRealismEnhancer:
    """Enhances agent outputs with dynamic variation, citations, and confidence indicators."""
    
    def __init__(self):
        self._citation_counter = 0
        self._confidence_cache: dict[str, float] = {}
    
    def enhance_output(
        self,
        agent_name: str,
        output: dict,
        context: dict,
        retrieval_data: list[dict] | None = None,
    ) -> dict:
        """Enhance agent output with realism features."""
        try:
            enhanced = output.copy()
            
            # Add confidence indicators
            enhanced["confidence"] = self._calculate_confidence(
                agent_name, output, context, retrieval_data
            )
            
            # Add contextual citations
            enhanced["citations"] = self._generate_citations(
                agent_name, output, retrieval_data
            )
            
            # Add dynamic variation
            enhanced = self._add_dynamic_variation(enhanced, context)
            
            # Add grounding metadata
            enhanced["grounding"] = self._generate_grounding_metadata(
                agent_name, output, retrieval_data
            )
            
            # Add timestamp and version
            enhanced["generated_at"] = datetime.now().isoformat()
            enhanced["output_version"] = self._generate_version_hash(output)
            
            return enhanced
        except Exception as e:
            logger.error(f"Failed to enhance output: {e}")
            return output
    
    def _calculate_confidence(
        self,
        agent_name: str,
        output: dict,
        context: dict,
        retrieval_data: list[dict] | None,
    ) -> float:
        """Calculate confidence score for the output."""
        try:
            base_confidence = 0.7  # Base confidence
            
            # Increase confidence if retrieval data is available
            if retrieval_data and len(retrieval_data) > 0:
                base_confidence += 0.15
            
            # Increase confidence if output has structured data
            if isinstance(output, dict) and len(output) > 0:
                base_confidence += 0.1
            
            # Adjust based on context completeness
            context_fields = ["city", "university", "course", "monthly_budget"]
            context_completeness = sum(1 for field in context_fields if field in context and context[field])
            base_confidence += 0.05 * context_completeness
            
            # Cache confidence for consistency
            cache_key = f"{agent_name}_{hash(str(output))}"
            if cache_key not in self._confidence_cache:
                self._confidence_cache[cache_key] = min(1.0, base_confidence)
            
            return self._confidence_cache[cache_key]
        except Exception as e:
            logger.error(f"Failed to calculate confidence: {e}")
            return 0.5
    
    def _generate_citations(
        self,
        agent_name: str,
        output: dict,
        retrieval_data: list[dict] | None,
    ) -> list[dict]:
        """Generate contextual citations for the output."""
        citations = []
        
        try:
            if retrieval_data:
                for i, item in enumerate(retrieval_data[:3]):  # Max 3 citations
                    self._citation_counter += 1
                    citation = {
                        "id": f"cit_{self._citation_counter}",
                        "source": item.get("source", "Unknown"),
                        "confidence": item.get("confidence", 0.8),
                        "retrieved_at": item.get("retrieved_at", datetime.now().isoformat()),
                        "relevant_fields": self._extract_relevant_fields(item, output),
                    }
                    citations.append(citation)
            
            # Add internal citation for agent reasoning
            citations.append({
                "id": f"cit_agent_{agent_name}",
                "source": f"{agent_name}_agent",
                "confidence": 0.75,
                "type": "agent_reasoning",
                "retrieved_at": datetime.now().isoformat(),
            })
        except Exception as e:
            logger.error(f"Failed to generate citations: {e}")
        
        return citations
    
    def _extract_relevant_fields(self, retrieval_item: dict, output: dict) -> list[str]:
        """Extract fields from retrieval item that are relevant to output."""
        relevant_fields = []
        
        try:
            retrieval_keys = set(retrieval_item.keys())
            output_keys = set(output.keys()) if isinstance(output, dict) else set()
            
            # Find overlapping keys
            overlap = retrieval_keys & output_keys
            relevant_fields.extend(list(overlap)[:3])
            
            # If no overlap, use top-level fields from retrieval
            if not overlap:
                relevant_fields.extend(list(retrieval_keys)[:3])
        except Exception as e:
            logger.error(f"Failed to extract relevant fields: {e}")
        
        return relevant_fields
    
    def _add_dynamic_variation(self, output: dict, context: dict) -> dict:
        """Add dynamic variation to output to avoid repetitive responses."""
        try:
            # Add slight randomization to numeric values within reasonable bounds
            if isinstance(output, dict):
                for key, value in output.items():
                    if isinstance(value, (int, float)) and key.endswith(("inr", "amount", "budget", "cost")):
                        # Add ±5% variation for monetary values
                        variation = random.uniform(0.95, 1.05)
                        output[key] = round(value * variation, 2)
                    elif isinstance(value, str) and len(value) > 50:
                        # Slightly vary long text responses
                        if random.random() < 0.3:  # 30% chance to vary
                            variations = [
                                "Additionally, ",
                                "Furthermore, ",
                                "It's worth noting that ",
                                "Keep in mind that ",
                            ]
                            if not any(v in value for v in variations):
                                prefix = random.choice(variations)
                                output[key] = prefix + value[0].lower() + value[1:]
        except Exception as e:
            logger.error(f"Failed to add dynamic variation: {e}")
        
        return output
    
    def _generate_grounding_metadata(
        self,
        agent_name: str,
        output: dict,
        retrieval_data: list[dict] | None,
    ) -> dict:
        """Generate grounding metadata for the output."""
        grounding = {
            "agent": agent_name,
            "data_sources": [],
            "grounding_score": 0.0,
            "uncertainty_reasons": [],
        }
        
        try:
            # Track data sources
            if retrieval_data:
                grounding["data_sources"] = list(set(
                    item.get("source", "Unknown") for item in retrieval_data
                ))
            
            # Calculate grounding score
            grounding_score = 0.5  # Base score
            
            if retrieval_data and len(retrieval_data) > 0:
                grounding_score += 0.3
            
            if isinstance(output, dict) and len(output) > 0:
                grounding_score += 0.2
            
            grounding["grounding_score"] = min(1.0, grounding_score)
            
            # Identify uncertainty reasons
            if not retrieval_data:
                grounding["uncertainty_reasons"].append("No retrieval data available")
            
            if grounding_score < 0.7:
                grounding["uncertainty_reasons"].append("Low grounding score")
        except Exception as e:
            logger.error(f"Failed to generate grounding metadata: {e}")
        
        return grounding
    
    def _generate_version_hash(self, output: dict) -> str:
        """Generate a version hash for the output."""
        try:
            output_str = str(sorted(output.items()))
            return hashlib.md5(output_str.encode()).hexdigest()[:8]
        except Exception as e:
            logger.error(f"Failed to generate version hash: {e}")
            return "unknown"
    
    def add_confidence_badge(self, output: dict) -> dict:
        """Add a confidence badge to the output for UI display."""
        try:
            confidence = output.get("confidence", 0.5)
            
            if confidence >= 0.8:
                badge = {"level": "high", "label": "High Confidence", "color": "green"}
            elif confidence >= 0.6:
                badge = {"level": "medium", "label": "Medium Confidence", "color": "yellow"}
            else:
                badge = {"level": "low", "label": "Low Confidence", "color": "red"}
            
            output["confidence_badge"] = badge
        except Exception as e:
            logger.error(f"Failed to add confidence badge: {e}")
        
        return output
    
    def add_source_attribution(self, output: dict, retrieval_data: list[dict] | None) -> dict:
        """Add source attribution to the output."""
        try:
            if retrieval_data:
                sources = []
                for item in retrieval_data[:5]:  # Max 5 sources
                    source_info = {
                        "name": item.get("source", "Unknown"),
                        "confidence": item.get("confidence", 0.8),
                        "type": item.get("provider_type", "unknown"),
                    }
                    sources.append(source_info)
                
                output["sources"] = sources
        except Exception as e:
            logger.error(f"Failed to add source attribution: {e}")
        
        return output
    
    def validate_grounding(self, output: dict) -> dict:
        """Validate the grounding of the output."""
        try:
            validation = {
                "is_grounded": True,
                "issues": [],
                "warnings": [],
            }
            
            confidence = output.get("confidence", 0.5)
            if confidence < 0.5:
                validation["is_grounded"] = False
                validation["issues"].append("Low confidence score")
            
            citations = output.get("citations", [])
            if not citations:
                validation["warnings"].append("No citations available")
            
            grounding = output.get("grounding", {})
            grounding_score = grounding.get("grounding_score", 0.0)
            if grounding_score < 0.6:
                validation["warnings"].append("Low grounding score")
            
            output["grounding_validation"] = validation
        except Exception as e:
            logger.error(f"Failed to validate grounding: {e}")
        
        return output


# Global instance
output_realism_enhancer = OutputRealismEnhancer()


def get_output_realism_enhancer() -> OutputRealismEnhancer:
    """Get the global output realism enhancer instance."""
    return output_realism_enhancer
