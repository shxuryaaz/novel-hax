"""Layer modules for the novel-backstory consistency checker."""

from .layer1_ingestion import IngestionLayer
from .layer2_novel_understanding import NovelUnderstandingLayer
from .layer3_backstory_parsing import BackstoryParsingLayer
from .layer4_evidence_retrieval import EvidenceRetrievalLayer
from .layer5_reasoning_engine import ReasoningEngine
from .layer6_aggregation import AggregationLayer
from .layer7_output import OutputLayer

__all__ = [
    "IngestionLayer",
    "NovelUnderstandingLayer",
    "BackstoryParsingLayer",
    "EvidenceRetrievalLayer",
    "ReasoningEngine",
    "AggregationLayer",
    "OutputLayer",
]

