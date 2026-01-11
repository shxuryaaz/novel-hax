"""Data models and schemas for the novel-backstory consistency checker."""

from .schemas import (
    DocumentChunk,
    NovelEvent,
    StateChange,
    Commitment,
    TimelineEntry,
    ConstraintNode,
    ConstraintEdge,
    ConstraintGraph,
    AtomicClaim,
    EvidenceSegment,
    ContradictionEvidence,
    ClaimValidationResult,
    FinalResult,
    NovelUnderstanding,
    BackstoryAnalysis,
    ClaimType,
    ContradictionType,
)

__all__ = [
    "DocumentChunk",
    "NovelEvent",
    "StateChange",
    "Commitment",
    "TimelineEntry",
    "ConstraintNode",
    "ConstraintEdge",
    "ConstraintGraph",
    "AtomicClaim",
    "EvidenceSegment",
    "ContradictionEvidence",
    "ClaimValidationResult",
    "FinalResult",
    "NovelUnderstanding",
    "BackstoryAnalysis",
    "ClaimType",
    "ContradictionType",
]

