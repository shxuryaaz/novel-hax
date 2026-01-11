"""
Layer 6: Aggregation
Combine claim validation results into final label and score.
"""

from typing import List, Dict, Any

from src.models import (
    ClaimValidationResult,
    FinalResult,
    ContradictionType,
)
from src.utils.config_loader import Config


class AggregationLayer:
    """Layer 6: Aggregation of claim results into final label."""
    
    def __init__(self, config: Config):
        """
        Initialize aggregation layer.
        
        Args:
            config: System configuration
        """
        self.config = config
    
    def aggregate_results(
        self,
        claim_results: List[ClaimValidationResult],
    ) -> FinalResult:
        """
        Aggregate claim validation results into final label.
        
        Args:
            claim_results: List of claim validation results
            
        Returns:
            FinalResult with binary label and rationale
        """
        if not claim_results:
            return FinalResult(
                label=0,
                confidence=0.0,
                total_claims=0,
                compatible_claims=0,
                contradictory_claims=0,
                claim_results=[],
                overall_rationale="No claims to validate.",
                has_hard_contradiction=False,
                weighted_score=None,
            )
        
        # Check for hard contradictions
        has_hard_contradiction = self._check_hard_contradictions(claim_results)
        
        # Count compatible vs contradictory
        compatible_count = sum(1 for r in claim_results if r.is_compatible)
        contradictory_count = len(claim_results) - compatible_count
        
        # Calculate weighted score if enabled
        weighted_score: float | None = None
        if self.config.aggregation.weighted_scoring:
            weighted_score = self._calculate_weighted_score(claim_results)
        else:
            # Simple score: proportion compatible
            weighted_score = compatible_count / len(claim_results)
        
        # Determine final label
        # Hard contradiction -> label 0
        # Otherwise, compare weighted score to threshold
        if has_hard_contradiction:
            label = 0
            confidence = 1.0 - min(1.0, weighted_score) if weighted_score is not None else 0.0
        else:
            if weighted_score is not None:
                label = 1 if weighted_score >= self.config.aggregation.final_threshold else 0
                confidence = weighted_score if label == 1 else 1.0 - weighted_score
            else:
                # Fallback: majority vote
                label = 1 if compatible_count > contradictory_count else 0
                confidence = compatible_count / len(claim_results) if label == 1 else contradictory_count / len(claim_results)
        
        # Generate overall rationale
        overall_rationale = self._generate_overall_rationale(
            label,
            has_hard_contradiction,
            compatible_count,
            contradictory_count,
            weighted_score,
            claim_results,
        )
        
        return FinalResult(
            label=label,
            confidence=confidence,
            total_claims=len(claim_results),
            compatible_claims=compatible_count,
            contradictory_claims=contradictory_count,
            claim_results=claim_results,
            overall_rationale=overall_rationale,
            has_hard_contradiction=has_hard_contradiction,
            weighted_score=weighted_score,
        )
    
    def _check_hard_contradictions(
        self,
        claim_results: List[ClaimValidationResult],
    ) -> bool:
        """Check if any hard contradictions exist (above threshold)."""
        for result in claim_results:
            for contradiction in result.contradictions:
                # Check if contradiction confidence exceeds threshold
                if contradiction.confidence >= self.config.aggregation.hard_contradiction_threshold:
                    # Check if it's a direct or causal contradiction
                    if contradiction.contradiction_type in [
                        ContradictionType.DIRECT,
                        ContradictionType.CAUSAL,
                    ]:
                        return True
        return False
    
    def _calculate_weighted_score(
        self,
        claim_results: List[ClaimValidationResult],
    ) -> float:
        """Calculate weighted compatibility score."""
        if not claim_results:
            return 0.0
        
        weights = self.config.aggregation.claim_weights
        total_weight = 0.0
        weighted_sum = 0.0
        
        for result in claim_results:
            # Calculate claim weight based on contradiction types
            claim_weight = 1.0  # Default weight
            
            if not result.is_compatible:
                # Reduce weight based on contradiction types
                max_contradiction_weight = 0.0
                for contradiction in result.contradictions:
                    contr_type_str = contradiction.contradiction_type.value
                    if contr_type_str in weights:
                        max_contradiction_weight = max(
                            max_contradiction_weight,
                            weights[contr_type_str],
                        )
                
                # Weight inversely proportional to contradiction severity
                if max_contradiction_weight > 0:
                    claim_weight = 1.0 - max_contradiction_weight
            
            # Weight by confidence
            claim_score = result.confidence if result.is_compatible else (1.0 - result.confidence)
            weighted_sum += claim_weight * claim_score
            total_weight += claim_weight
        
        if total_weight == 0:
            return 0.0
        
        return weighted_sum / total_weight
    
    def _generate_overall_rationale(
        self,
        label: int,
        has_hard_contradiction: bool,
        compatible_count: int,
        contradictory_count: int,
        weighted_score: float | None,
        claim_results: List[ClaimValidationResult],
    ) -> str:
        """Generate overall rationale for the final result."""
        rationale_parts: List[str] = []
        
        rationale_parts.append(f"Validated {len(claim_results)} claims from backstory.")
        rationale_parts.append(f"Compatible: {compatible_count}, Contradictory: {contradictory_count}.")
        
        if has_hard_contradiction:
            rationale_parts.append("Hard contradiction detected (direct or causal).")
        
        if weighted_score is not None:
            rationale_parts.append(f"Weighted compatibility score: {weighted_score:.2f}.")
            rationale_parts.append(f"Threshold: {self.config.aggregation.final_threshold:.2f}.")
        
        if label == 0:
            # List key contradictions
            key_contradictions: List[str] = []
            for result in claim_results:
                if not result.is_compatible and result.contradictions:
                    for contr in result.contradictions[:1]:  # One per claim
                        key_contradictions.append(f"Claim '{result.claim_id[:8]}...': {contr.reasoning[:100]}")
            
            if key_contradictions:
                rationale_parts.append("Key contradictions:")
                rationale_parts.extend(key_contradictions[:3])  # Top 3
        else:
            rationale_parts.append("Backstory is causally and logically consistent with the novel.")
        
        return " ".join(rationale_parts)

