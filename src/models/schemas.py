"""
Pydantic schemas for data structures used throughout the system.
Ensures type safety and validation.
"""

from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any, Literal
from datetime import datetime
from enum import Enum


class ClaimType(str, Enum):
    """Types of claims extracted from backstory."""
    FACT = "fact"
    CONSTRAINT = "constraint"
    BEHAVIOR = "behavior"
    RELATIONSHIP = "relationship"
    TRAIT = "trait"
    EVENT = "event"


class ContradictionType(str, Enum):
    """Types of contradictions detected."""
    DIRECT = "direct_contradiction"
    CAUSAL = "causal_impossibility"
    BEHAVIORAL = "behavioral_mismatch"
    TEMPORAL = "temporal_inconsistency"
    LOGICAL = "logical_inconsistency"


class DocumentChunk(BaseModel):
    """Represents a chunk of the novel document."""
    id: str
    text: str
    index: int = Field(description="Global index in the document")
    chapter: Optional[int] = Field(default=None, description="Chapter number if applicable")
    offset: int = Field(description="Character offset in original document")
    metadata: Dict[str, Any] = Field(default_factory=dict)


class NovelEvent(BaseModel):
    """Represents an event extracted from the novel."""
    actor: str = Field(description="Character performing the action")
    action: str = Field(description="Action performed")
    target: Optional[str] = Field(default=None, description="Target of the action")
    outcome: Optional[str] = Field(default=None, description="Result or outcome")
    timestamp: Optional[float] = Field(default=None, description="Relative timestamp in novel timeline")
    chapter: Optional[int] = Field(default=None)
    evidence_text: str = Field(description="Text from novel supporting this event")
    confidence: float = Field(default=1.0, ge=0.0, le=1.0)


class StateChange(BaseModel):
    """Represents a state change in character beliefs, goals, or fears."""
    character: str
    state_type: Literal["belief", "goal", "fear", "commitment"]
    old_value: Optional[str] = Field(default=None)
    new_value: str
    timestamp: Optional[float] = None
    chapter: Optional[int] = None
    evidence_text: str
    confidence: float = Field(default=1.0, ge=0.0, le=1.0)


class Commitment(BaseModel):
    """Represents a commitment, promise, or irreversible action."""
    character: str
    commitment_type: Literal["promise", "rule", "irreversible_action", "oath"]
    content: str
    timestamp: Optional[float] = None
    chapter: Optional[int] = None
    evidence_text: str
    is_fulfilled: Optional[bool] = Field(default=None, description="Whether commitment is fulfilled later")
    confidence: float = Field(default=1.0, ge=0.0, le=1.0)


class TimelineEntry(BaseModel):
    """Entry in the character evolution timeline."""
    timestamp: float
    character: str
    event: Optional[NovelEvent] = None
    state_change: Optional[StateChange] = None
    commitment: Optional[Commitment] = None
    chapter: Optional[int] = None


class ConstraintNode(BaseModel):
    """Node in the constraint graph."""
    id: str
    node_type: Literal["event", "state", "commitment", "claim"]
    content: str
    timestamp: Optional[float] = None


class ConstraintEdge(BaseModel):
    """Edge in the constraint graph representing relationships."""
    source: str
    target: str
    edge_type: Literal["causes", "contradicts", "enables", "prevents", "depends_on"]
    confidence: float = Field(default=1.0, ge=0.0, le=1.0)


class ConstraintGraph(BaseModel):
    """Graph representing constraints and relationships in the novel."""
    nodes: List[ConstraintNode]
    edges: List[ConstraintEdge]


class AtomicClaim(BaseModel):
    """Atomic claim extracted from backstory."""
    id: str
    claim_type: ClaimType
    text: str
    character: Optional[str] = Field(default=None, description="Character this claim relates to")
    expected_implications: List[str] = Field(default_factory=list, description="Expected future implications")
    constraints: List[str] = Field(default_factory=list, description="Constraints this claim imposes")
    confidence: float = Field(default=1.0, ge=0.0, le=1.0)


class EvidenceSegment(BaseModel):
    """Evidence segment retrieved for a claim."""
    chunk_id: str
    text: str
    relevance_score: float = Field(ge=0.0, le=1.0)
    chapter: Optional[int] = None
    offset: int = 0
    timestamp: Optional[float] = None


class ContradictionEvidence(BaseModel):
    """Evidence of a contradiction."""
    contradiction_type: ContradictionType
    claim_id: str
    evidence_segments: List[EvidenceSegment]
    reasoning: str
    confidence: float = Field(ge=0.0, le=1.0)
    rule_check_result: Optional[bool] = Field(default=None, description="Result of rule-based check")


class ClaimValidationResult(BaseModel):
    """Validation result for a single claim."""
    claim_id: str
    is_compatible: bool = Field(description="True if claim is compatible, False if contradictory")
    confidence: float = Field(ge=0.0, le=1.0)
    contradictions: List[ContradictionEvidence] = Field(default_factory=list)
    supporting_evidence: List[EvidenceSegment] = Field(default_factory=list)
    rationale: str = Field(default="", description="Human-readable rationale")


class FinalResult(BaseModel):
    """Final result of the consistency check."""
    label: Literal[0, 1] = Field(description="1 = consistent, 0 = inconsistent")
    confidence: float = Field(ge=0.0, le=1.0)
    total_claims: int
    compatible_claims: int
    contradictory_claims: int
    claim_results: List[ClaimValidationResult]
    overall_rationale: str
    has_hard_contradiction: bool = Field(description="True if any hard contradiction found")
    weighted_score: Optional[float] = Field(default=None, description="Weighted compatibility score")


class NovelUnderstanding(BaseModel):
    """Complete understanding of the novel."""
    events: List[NovelEvent]
    state_changes: List[StateChange]
    commitments: List[Commitment]
    timeline: List[TimelineEntry]
    constraint_graph: ConstraintGraph
    total_chapters: Optional[int] = None
    total_words: int = 0


class BackstoryAnalysis(BaseModel):
    """Analysis of the backstory."""
    atomic_claims: List[AtomicClaim]
    implied_constraints: List[str]
    expected_behaviors: List[str]
    main_character: Optional[str] = None

