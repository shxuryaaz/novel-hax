"""
Layer 4: Evidence Retrieval
Retrieve relevant evidence segments for each claim from Pathway store.
"""

from typing import List, Tuple, Optional
from collections import defaultdict

from src.models import AtomicClaim, EvidenceSegment, DocumentChunk, TimelineEntry
from src.layers.layer1_ingestion import IngestionLayer
from src.layers.layer2_novel_understanding import NovelUnderstandingLayer
from src.utils.config_loader import Config


class EvidenceRetrievalLayer:
    """Layer 4: Evidence retrieval from Pathway store."""
    
    def __init__(
        self,
        config: Config,
        ingestion_layer: IngestionLayer,
        novel_understanding: Optional[object] = None,
    ):
        """
        Initialize evidence retrieval layer.
        
        Args:
            config: System configuration
            ingestion_layer: Layer 1 ingestion instance
            novel_understanding: Optional NovelUnderstanding from Layer 2
        """
        self.config = config
        self.ingestion_layer = ingestion_layer
        self.novel_understanding = novel_understanding
    
    def retrieve_evidence(
        self,
        claim: AtomicClaim,
        timeline: Optional[List[TimelineEntry]] = None,
    ) -> List[EvidenceSegment]:
        """
        Retrieve relevant evidence segments for a claim.
        
        Args:
            claim: Atomic claim to find evidence for
            timeline: Optional timeline for ordering
            
        Returns:
            List of EvidenceSegment objects sorted by relevance
        """
        # Search for relevant chunks
        search_results = self.ingestion_layer.search_by_text(
            query=claim.text,
            top_k=self.config.retrieval.max_segments_per_claim,
        )
        
        # Convert to EvidenceSegment objects
        evidence_segments: List[EvidenceSegment] = []
        for chunk, similarity_score in search_results:
            # Filter by similarity threshold
            if similarity_score < self.config.retrieval.similarity_threshold:
                continue
            
            # Find timestamp if timeline available
            timestamp = None
            if timeline and chunk.chapter is not None:
                # Find timeline entry for this chapter/offset
                for entry in timeline:
                    if entry.chapter == chunk.chapter:
                        timestamp = entry.timestamp
                        break
            
            segment = EvidenceSegment(
                chunk_id=chunk.id,
                text=chunk.text,
                relevance_score=similarity_score,
                chapter=chunk.chapter,
                offset=chunk.offset,
                timestamp=timestamp,
            )
            evidence_segments.append(segment)
        
        # If timeline grouping enabled, reorder by timeline
        if self.config.retrieval.timeline_grouping and timeline:
            evidence_segments = self._group_by_timeline(evidence_segments, timeline)
        
        # Limit to top_k
        return evidence_segments[:self.config.retrieval.top_k]
    
    def retrieve_evidence_for_claims(
        self,
        claims: List[AtomicClaim],
        timeline: Optional[List[TimelineEntry]] = None,
    ) -> dict[str, List[EvidenceSegment]]:
        """
        Retrieve evidence for all claims.
        
        Args:
            claims: List of atomic claims
            timeline: Optional timeline for ordering
            
        Returns:
            Dictionary mapping claim_id to list of evidence segments
        """
        evidence_map: dict[str, List[EvidenceSegment]] = {}
        
        for claim in claims:
            evidence = self.retrieve_evidence(claim, timeline)
            evidence_map[claim.id] = evidence
        
        return evidence_map
    
    def _group_by_timeline(
        self,
        segments: List[EvidenceSegment],
        timeline: List[TimelineEntry],
    ) -> List[EvidenceSegment]:
        """Group and order segments by timeline position."""
        # Sort segments by timestamp (or chapter/offset as fallback)
        def get_timestamp(seg: EvidenceSegment) -> float:
            if seg.timestamp is not None:
                return seg.timestamp
            # Fallback to chapter-based ordering
            if seg.chapter is not None:
                return float(seg.chapter) * 1000.0
            return float(seg.offset) / 1000.0
        
        sorted_segments = sorted(segments, key=get_timestamp)
        return sorted_segments
    
    def retrieve_character_evidence(
        self,
        character_name: str,
        top_k: Optional[int] = None,
    ) -> List[EvidenceSegment]:
        """
        Retrieve all evidence related to a character.
        
        Args:
            character_name: Name of character
            top_k: Maximum number of segments to return
            
        Returns:
            List of evidence segments
        """
        if top_k is None:
            top_k = self.config.retrieval.top_k
        
        # Search for character mentions
        search_results = self.ingestion_layer.search_by_text(
            query=character_name,
            top_k=top_k * 2,  # Get more, then filter
        )
        
        evidence_segments: List[EvidenceSegment] = []
        for chunk, similarity_score in search_results:
            # Check if character is actually mentioned in chunk
            if character_name.lower() not in chunk.text.lower():
                continue
            
            segment = EvidenceSegment(
                chunk_id=chunk.id,
                text=chunk.text,
                relevance_score=similarity_score,
                chapter=chunk.chapter,
                offset=chunk.offset,
                timestamp=None,
            )
            evidence_segments.append(segment)
        
        return evidence_segments[:top_k]

