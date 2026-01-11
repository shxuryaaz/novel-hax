"""
Layer 5: Reasoning Engine
Check claims for contradictions, causal impossibilities, and behavioral mismatches.
"""

from typing import List, Optional, Dict, Any
import json

from src.models import (
    AtomicClaim,
    EvidenceSegment,
    ContradictionEvidence,
    ClaimValidationResult,
    ContradictionType,
    NovelEvent,
    StateChange,
    Commitment,
    TimelineEntry,
    ConstraintGraph,
)
from src.utils.config_loader import Config
from src.utils.llm_client import LLMClient


class ReasoningEngine:
    """Layer 5: Reasoning engine for claim validation."""
    
    def __init__(self, config: Config, llm_client: LLMClient):
        """
        Initialize reasoning engine.
        
        Args:
            config: System configuration
            llm_client: LLM client for reasoning
        """
        self.config = config
        self.llm_client = llm_client
    
    def validate_claim(
        self,
        claim: AtomicClaim,
        evidence_segments: List[EvidenceSegment],
        novel_understanding: Optional[object] = None,
    ) -> ClaimValidationResult:
        """
        Validate a single claim against evidence.
        
        Args:
            claim: Atomic claim to validate
            evidence_segments: Retrieved evidence segments
            novel_understanding: Optional NovelUnderstanding for context
            
        Returns:
            ClaimValidationResult with validation outcome
        """
        contradictions: List[ContradictionEvidence] = []
        supporting_evidence: List[EvidenceSegment] = []
        
        # Rule-based checks
        if self.config.reasoning.use_rule_checks:
            rule_result = self._rule_based_check(claim, evidence_segments, novel_understanding)
            if rule_result is not None:
                contradictions.extend(rule_result)
        
        # LLM-based reasoning
        if self.config.reasoning.use_llm_reasoning and evidence_segments:
            llm_result = self._llm_based_reasoning(claim, evidence_segments, novel_understanding)
            if llm_result:
                contradictions.extend(llm_result.get("contradictions", []))
                supporting_evidence.extend(llm_result.get("supporting", []))
        
        # Classify contradictions by type
        contradiction_types = self._classify_contradictions(claim, contradictions, evidence_segments)
        
        # Determine compatibility
        is_compatible = len(contradictions) == 0 or not any(
            c.contradiction_type in [
                ContradictionType.DIRECT,
                ContradictionType.CAUSAL,
            ] for c in contradictions
        )
        
        # Calculate confidence
        if contradictions:
            # Lower confidence if contradictions found
            max_contradiction_confidence = max(c.confidence for c in contradictions)
            confidence = 1.0 - max_contradiction_confidence
        else:
            # Higher confidence if no contradictions and supporting evidence
            confidence = min(0.9, 0.5 + len(supporting_evidence) * 0.1)
        
        # Generate rationale
        rationale = self._generate_rationale(claim, is_compatible, contradictions, supporting_evidence)
        
        return ClaimValidationResult(
            claim_id=claim.id,
            is_compatible=is_compatible,
            confidence=confidence,
            contradictions=contradictions,
            supporting_evidence=supporting_evidence,
            rationale=rationale,
        )
    
    def _rule_based_check(
        self,
        claim: AtomicClaim,
        evidence_segments: List[EvidenceSegment],
        novel_understanding: Optional[object] = None,
    ) -> Optional[List[ContradictionEvidence]]:
        """Perform rule-based contradiction checks."""
        contradictions: List[ContradictionEvidence] = []
        
        if not novel_understanding:
            return None
        
        # Check direct contradictions in events
        for event in novel_understanding.events:
            if claim.character and event.actor != claim.character:
                continue
            
            # Simple keyword matching for contradictions
            claim_keywords = set(claim.text.lower().split())
            event_keywords = set(event.action.lower().split())
            
            # Check for direct negations
            negation_pairs = [
                ("killed", "alive"),
                ("died", "living"),
                ("hated", "loved"),
                ("refused", "accepted"),
            ]
            
            for neg_pair in negation_pairs:
                if (neg_pair[0] in claim.text.lower() and neg_pair[1] in event.action.lower()) or \
                   (neg_pair[1] in claim.text.lower() and neg_pair[0] in event.action.lower()):
                    # Found potential contradiction
                    evidence = EvidenceSegment(
                        chunk_id="",
                        text=event.evidence_text,
                        relevance_score=0.8,
                        chapter=event.chapter,
                        offset=0,
                        timestamp=event.timestamp,
                    )
                    
                    contradiction = ContradictionEvidence(
                        contradiction_type=ContradictionType.DIRECT,
                        claim_id=claim.id,
                        evidence_segments=[evidence],
                        reasoning=f"Direct contradiction: claim states '{neg_pair[0] if neg_pair[0] in claim.text.lower() else neg_pair[1]}' but event shows opposite",
                        confidence=0.7,
                        rule_check_result=True,
                    )
                    contradictions.append(contradiction)
        
        return contradictions if contradictions else None
    
    def _llm_based_reasoning(
        self,
        claim: AtomicClaim,
        evidence_segments: List[EvidenceSegment],
        novel_understanding: Optional[object] = None,
    ) -> Optional[Dict[str, Any]]:
        """Perform LLM-based reasoning to detect contradictions."""
        # Build evidence context
        evidence_text = "\n\n".join([
            f"[Evidence {i+1}, Chapter {seg.chapter}, Score: {seg.relevance_score:.2f}]\n{seg.text}"
            for i, seg in enumerate(evidence_segments[:self.config.reasoning.max_evidence_per_claim])
        ])
        
        # Build novel understanding context if available
        context_info = ""
        if novel_understanding:
            context_info = f"""
Novel Events: {len(novel_understanding.events)}
State Changes: {len(novel_understanding.state_changes)}
Commitments: {len(novel_understanding.commitments)}
"""
        
        system_prompt = """You are an expert at detecting contradictions between claims and evidence.

Analyze whether the claim contradicts the evidence. Look for:
1. Direct contradictions: Explicit statements that contradict the claim
2. Causal impossibilities: Events or states that cannot logically result from the claim
3. Behavioral mismatches: Actions inconsistent with the claim's implications

Be precise and only flag clear contradictions. Consider context and temporal ordering."""
        
        prompt = f"""Analyze this claim against the provided evidence:

CLAIM:
{claim.text}
Type: {claim.claim_type}
Character: {claim.character or "N/A"}
Expected Implications: {', '.join(claim.expected_implications)}

EVIDENCE FROM NOVEL:
{evidence_text}

{context_info}

Determine if the claim is compatible with the evidence or if contradictions exist.
Return JSON with:
- contradictions: Array of contradiction objects (if any)
- supporting: Array of evidence indices that support the claim (if any)
- reasoning: Brief explanation

Each contradiction object should have:
- type: "direct_contradiction" | "causal_impossibility" | "behavioral_mismatch"
- evidence_indices: Array of evidence segment indices
- reasoning: Explanation of the contradiction
- confidence: 0.0 to 1.0"""
        
        schema = {
            "type": "object",
            "properties": {
                "contradictions": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "type": {
                                "type": "string",
                                "enum": ["direct_contradiction", "causal_impossibility", "behavioral_mismatch"],
                            },
                            "evidence_indices": {
                                "type": "array",
                                "items": {"type": "integer"},
                            },
                            "reasoning": {"type": "string"},
                            "confidence": {"type": "number", "minimum": 0.0, "maximum": 1.0},
                        },
                        "required": ["type", "evidence_indices", "reasoning", "confidence"],
                    },
                },
                "supporting": {
                    "type": "array",
                    "items": {"type": "integer"},
                },
                "reasoning": {"type": "string"},
            },
            "required": ["contradictions", "supporting", "reasoning"],
        }
        
        try:
            response = self.llm_client.call_structured(prompt, system_prompt, schema)
            
            # Convert to ContradictionEvidence objects
            contradictions: List[ContradictionEvidence] = []
            for contr_data in response.get("contradictions", []):
                # Get evidence segments by index
                evidence_indices = contr_data.get("evidence_indices", [])
                contr_evidence = [
                    evidence_segments[i]
                    for i in evidence_indices
                    if 0 <= i < len(evidence_segments)
                ]
                
                if not contr_evidence:
                    continue
                
                contr_type_str = contr_data.get("type", "direct_contradiction")
                try:
                    contr_type = ContradictionType(contr_type_str)
                except ValueError:
                    contr_type = ContradictionType.DIRECT
                
                contradiction = ContradictionEvidence(
                    contradiction_type=contr_type,
                    claim_id=claim.id,
                    evidence_segments=contr_evidence,
                    reasoning=contr_data.get("reasoning", ""),
                    confidence=contr_data.get("confidence", 0.7),
                    rule_check_result=None,
                )
                contradictions.append(contradiction)
            
            # Get supporting evidence by index
            supporting_indices = response.get("supporting", [])
            supporting_evidence = [
                evidence_segments[i]
                for i in supporting_indices
                if 0 <= i < len(evidence_segments)
            ]
            
            return {
                "contradictions": contradictions,
                "supporting": supporting_evidence,
                "reasoning": response.get("reasoning", ""),
            }
        except Exception as e:
            print(f"Error in LLM-based reasoning: {e}")
            return None
    
    def _classify_contradictions(
        self,
        claim: AtomicClaim,
        contradictions: List[ContradictionEvidence],
        evidence_segments: List[EvidenceSegment],
    ) -> Dict[ContradictionType, int]:
        """Classify contradictions by type."""
        type_counts: Dict[ContradictionType, int] = {}
        for contr in contradictions:
            type_counts[contr.contradiction_type] = type_counts.get(contr.contradiction_type, 0) + 1
        return type_counts
    
    def _generate_rationale(
        self,
        claim: AtomicClaim,
        is_compatible: bool,
        contradictions: List[ContradictionEvidence],
        supporting_evidence: List[EvidenceSegment],
    ) -> str:
        """Generate human-readable rationale."""
        if is_compatible:
            if supporting_evidence:
                return f"Claim '{claim.text}' is compatible with the novel. Found {len(supporting_evidence)} supporting evidence segments."
            else:
                return f"Claim '{claim.text}' is compatible (no contradictions found, though limited supporting evidence)."
        else:
            contradiction_summary = "; ".join([
                f"{c.contradiction_type.value}: {c.reasoning}"
                for c in contradictions[:3]  # Limit to first 3
            ])
            return f"Claim '{claim.text}' contradicts the novel. {contradiction_summary}"

