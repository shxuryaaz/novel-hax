"""
Layer 2: Novel Understanding
Extract events, state changes, commitments from novel.
Build timeline and constraint graph.
"""

from typing import List, Optional, Dict, Any
import json
import uuid
from collections import defaultdict

from src.models import (
    NovelEvent,
    StateChange,
    Commitment,
    TimelineEntry,
    ConstraintNode,
    ConstraintEdge,
    ConstraintGraph,
    NovelUnderstanding,
    DocumentChunk,
)
from src.utils.config_loader import Config
from src.utils.llm_client import LLMClient


class NovelUnderstandingLayer:
    """Layer 2: Novel Understanding and extraction."""
    
    def __init__(self, config: Config, llm_client: LLMClient):
        """
        Initialize novel understanding layer.
        
        Args:
            config: System configuration
            llm_client: LLM client for extraction
        """
        self.config = config
        self.llm_client = llm_client
    
    def understand_novel(
        self,
        chunks: List[DocumentChunk],
    ) -> NovelUnderstanding:
        """
        Extract comprehensive understanding from novel.
        
        Args:
            chunks: Document chunks from Layer 1
            
        Returns:
            NovelUnderstanding object with all extracted information
        """
        # Combine chunks into full text with positions
        full_text = self._combine_chunks(chunks)
        
        # Extract events
        events: List[NovelEvent] = []
        if self.config.novel_understanding.extract_events:
            events = self._extract_events(chunks)
        
        # Extract state changes
        state_changes: List[StateChange] = []
        if self.config.novel_understanding.extract_state_changes:
            state_changes = self._extract_state_changes(chunks)
        
        # Extract commitments
        commitments: List[Commitment] = []
        if self.config.novel_understanding.extract_commitments:
            commitments = self._extract_commitments(chunks)
        
        # Build timeline
        timeline: List[TimelineEntry] = []
        if self.config.novel_understanding.build_timeline:
            timeline = self._build_timeline(events, state_changes, commitments)
        
        # Build constraint graph
        constraint_graph: ConstraintGraph
        if self.config.novel_understanding.build_constraint_graph:
            constraint_graph = self._build_constraint_graph(events, state_changes, commitments, timeline)
        else:
            constraint_graph = ConstraintGraph(nodes=[], edges=[])
        
        # Count chapters
        total_chapters = len(set(c.chapter for c in chunks if c.chapter is not None))
        total_words = sum(c.metadata.get("word_count", len(c.text.split())) for c in chunks)
        
        return NovelUnderstanding(
            events=events,
            state_changes=state_changes,
            commitments=commitments,
            timeline=timeline,
            constraint_graph=constraint_graph,
            total_chapters=total_chapters if total_chapters > 0 else None,
            total_words=total_words,
        )
    
    def _combine_chunks(self, chunks: List[DocumentChunk]) -> str:
        """Combine chunks into full text."""
        return "\n".join(c.text for c in sorted(chunks, key=lambda x: x.index))
    
    def _extract_events(self, chunks: List[DocumentChunk]) -> List[NovelEvent]:
        """Extract events from novel chunks."""
        events: List[NovelEvent] = []
        
        # Process chunks in batches for efficiency
        batch_size = 10
        for i in range(0, len(chunks), batch_size):
            batch = chunks[i:i + batch_size]
            batch_events = self._extract_events_from_batch(batch)
            events.extend(batch_events)
        
        # Sort by position
        events.sort(key=lambda e: e.timestamp if e.timestamp else 0)
        
        return events
    
    def _extract_events_from_batch(self, chunks: List[DocumentChunk]) -> List[NovelEvent]:
        """Extract events from a batch of chunks."""
        if not chunks:
            return []
        
        # Build context for LLM
        context = "\n\n".join([
            f"[Chunk {c.index}, Chapter {c.chapter}, Offset {c.offset}]\n{c.text}"
            for c in chunks
        ])
        
        system_prompt = """You are an expert at extracting narrative events from text. Extract all events involving characters performing actions.

For each event, identify:
- actor: The character performing the action
- action: What they did (verb phrase)
- target: Who or what the action targets (if applicable)
- outcome: The result or consequence (if clear)
- evidence_text: The exact text supporting this event

Return a JSON array of events. Be precise and only extract clear events."""
        
        prompt = f"""Extract all narrative events from the following text chunks:

{context}

Return a JSON array with this structure:
[
  {{
    "actor": "character name",
    "action": "what they did",
    "target": "what or whom (optional)",
    "outcome": "result (optional)",
    "evidence_text": "supporting text"
  }}
]"""
        
        schema = {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "actor": {"type": "string"},
                    "action": {"type": "string"},
                    "target": {"type": "string"},
                    "outcome": {"type": "string"},
                    "evidence_text": {"type": "string"},
                },
                "required": ["actor", "action", "evidence_text"],
            },
        }
        
        try:
            response = self.llm_client.call_structured(prompt, system_prompt, schema)
            events_data = response if isinstance(response, list) else response.get("events", [])
            
            # Convert to NovelEvent objects
            events: List[NovelEvent] = []
            for idx, event_data in enumerate(events_data):
                # Find which chunk this event came from
                chunk = self._find_source_chunk(event_data.get("evidence_text", ""), chunks)
                
                event = NovelEvent(
                    actor=event_data.get("actor", ""),
                    action=event_data.get("action", ""),
                    target=event_data.get("target"),
                    outcome=event_data.get("outcome"),
                    timestamp=float(chunk.index) if chunk else None,
                    chapter=chunk.chapter if chunk else None,
                    evidence_text=event_data.get("evidence_text", ""),
                    confidence=1.0,
                )
                events.append(event)
            
            return events
        except Exception as e:
            print(f"Error extracting events from batch: {e}")
            return []
    
    def _extract_state_changes(self, chunks: List[DocumentChunk]) -> List[StateChange]:
        """Extract state changes (beliefs, goals, fears) from novel."""
        state_changes: List[StateChange] = []
        
        batch_size = 10
        for i in range(0, len(chunks), batch_size):
            batch = chunks[i:i + batch_size]
            batch_changes = self._extract_state_changes_from_batch(batch)
            state_changes.extend(batch_changes)
        
        return state_changes
    
    def _extract_state_changes_from_batch(self, chunks: List[DocumentChunk]) -> List[StateChange]:
        """Extract state changes from a batch of chunks."""
        if not chunks:
            return []
        
        context = "\n\n".join([
            f"[Chunk {c.index}, Chapter {c.chapter}]\n{c.text}"
            for c in chunks
        ])
        
        system_prompt = """You are an expert at extracting character state changes from narrative text. Extract changes in beliefs, goals, fears, and commitments.

For each state change, identify:
- character: The character whose state changed
- state_type: "belief", "goal", "fear", or "commitment"
- old_value: Previous state (if mentioned)
- new_value: New state
- evidence_text: Supporting text

Return a JSON array of state changes."""
        
        prompt = f"""Extract all character state changes from:

{context}

Return JSON array:
[
  {{
    "character": "character name",
    "state_type": "belief|goal|fear|commitment",
    "old_value": "previous state (optional)",
    "new_value": "new state",
    "evidence_text": "supporting text"
  }}
]"""
        
        schema = {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "character": {"type": "string"},
                    "state_type": {"type": "string", "enum": ["belief", "goal", "fear", "commitment"]},
                    "old_value": {"type": "string"},
                    "new_value": {"type": "string"},
                    "evidence_text": {"type": "string"},
                },
                "required": ["character", "state_type", "new_value", "evidence_text"],
            },
        }
        
        try:
            response = self.llm_client.call_structured(prompt, system_prompt, schema)
            changes_data = response if isinstance(response, list) else response.get("state_changes", [])
            
            state_changes: List[StateChange] = []
            for change_data in changes_data:
                chunk = self._find_source_chunk(change_data.get("evidence_text", ""), chunks)
                
                state_change = StateChange(
                    character=change_data.get("character", ""),
                    state_type=change_data.get("state_type", "belief"),
                    old_value=change_data.get("old_value"),
                    new_value=change_data.get("new_value", ""),
                    timestamp=float(chunk.index) if chunk else None,
                    chapter=chunk.chapter if chunk else None,
                    evidence_text=change_data.get("evidence_text", ""),
                    confidence=1.0,
                )
                state_changes.append(state_change)
            
            return state_changes
        except Exception as e:
            print(f"Error extracting state changes: {e}")
            return []
    
    def _extract_commitments(self, chunks: List[DocumentChunk]) -> List[Commitment]:
        """Extract commitments, promises, and irreversible actions."""
        commitments: List[Commitment] = []
        
        batch_size = 10
        for i in range(0, len(chunks), batch_size):
            batch = chunks[i:i + batch_size]
            batch_commitments = self._extract_commitments_from_batch(batch)
            commitments.extend(batch_commitments)
        
        return commitments
    
    def _extract_commitments_from_batch(self, chunks: List[DocumentChunk]) -> List[Commitment]:
        """Extract commitments from a batch of chunks."""
        if not chunks:
            return []
        
        context = "\n\n".join([
            f"[Chunk {c.index}, Chapter {c.chapter}]\n{c.text}"
            for c in chunks
        ])
        
        system_prompt = """Extract commitments, promises, rules, oaths, and irreversible actions from narrative text."""
        
        prompt = f"""Extract commitments from:

{context}

Return JSON array:
[
  {{
    "character": "character name",
    "commitment_type": "promise|rule|irreversible_action|oath",
    "content": "what was committed to",
    "evidence_text": "supporting text"
  }}
]"""
        
        schema = {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "character": {"type": "string"},
                    "commitment_type": {"type": "string", "enum": ["promise", "rule", "irreversible_action", "oath"]},
                    "content": {"type": "string"},
                    "evidence_text": {"type": "string"},
                },
                "required": ["character", "commitment_type", "content", "evidence_text"],
            },
        }
        
        try:
            response = self.llm_client.call_structured(prompt, system_prompt, schema)
            commitments_data = response if isinstance(response, list) else response.get("commitments", [])
            
            commitments: List[Commitment] = []
            for comm_data in commitments_data:
                chunk = self._find_source_chunk(comm_data.get("evidence_text", ""), chunks)
                
                commitment = Commitment(
                    character=comm_data.get("character", ""),
                    commitment_type=comm_data.get("commitment_type", "promise"),
                    content=comm_data.get("content", ""),
                    timestamp=float(chunk.index) if chunk else None,
                    chapter=chunk.chapter if chunk else None,
                    evidence_text=comm_data.get("evidence_text", ""),
                    confidence=1.0,
                )
                commitments.append(commitment)
            
            return commitments
        except Exception as e:
            print(f"Error extracting commitments: {e}")
            return []
    
    def _build_timeline(self, events: List[NovelEvent], state_changes: List[StateChange], commitments: List[Commitment]) -> List[TimelineEntry]:
        """Build unified timeline from events, state changes, and commitments."""
        timeline: List[TimelineEntry] = []
        
        # Collect all timeline entries
        for event in events:
            entry = TimelineEntry(
                timestamp=event.timestamp if event.timestamp else 0.0,
                character=event.actor,
                event=event,
                chapter=event.chapter,
            )
            timeline.append(entry)
        
        for state_change in state_changes:
            entry = TimelineEntry(
                timestamp=state_change.timestamp if state_change.timestamp else 0.0,
                character=state_change.character,
                state_change=state_change,
                chapter=state_change.chapter,
            )
            timeline.append(entry)
        
        for commitment in commitments:
            entry = TimelineEntry(
                timestamp=commitment.timestamp if commitment.timestamp else 0.0,
                character=commitment.character,
                commitment=commitment,
                chapter=commitment.chapter,
            )
            timeline.append(entry)
        
        # Sort by timestamp
        timeline.sort(key=lambda e: e.timestamp)
        
        return timeline
    
    def _build_constraint_graph(self, events: List[NovelEvent], state_changes: List[StateChange], commitments: List[Commitment], timeline: List[TimelineEntry]) -> ConstraintGraph:
        """Build constraint graph representing relationships and dependencies."""
        nodes: List[ConstraintNode] = []
        edges: List[ConstraintEdge] = []
        node_ids: Dict[str, str] = {}  # Map content to node ID
        
        # Create nodes for events
        for event in events:
            node_id = str(uuid.uuid4())
            content = f"{event.actor} {event.action}"
            node_ids[content] = node_id
            nodes.append(ConstraintNode(
                id=node_id,
                node_type="event",
                content=content,
                timestamp=event.timestamp,
            ))
        
        # Create nodes for state changes
        for state_change in state_changes:
            node_id = str(uuid.uuid4())
            content = f"{state_change.character} {state_change.state_type}: {state_change.new_value}"
            node_ids[content] = node_id
            nodes.append(ConstraintNode(
                id=node_id,
                node_type="state",
                content=content,
                timestamp=state_change.timestamp,
            ))
        
        # Create nodes for commitments
        for commitment in commitments:
            node_id = str(uuid.uuid4())
            content = f"{commitment.character} {commitment.commitment_type}: {commitment.content}"
            node_ids[content] = node_id
            nodes.append(ConstraintNode(
                id=node_id,
                node_type="commitment",
                content=content,
                timestamp=commitment.timestamp,
            ))
        
        # Create edges based on temporal and logical relationships
        # Events can cause state changes
        for event in events:
            event_node_id = node_ids.get(f"{event.actor} {event.action}")
            if event_node_id:
                # Find state changes by same character after this event
                for state_change in state_changes:
                    if state_change.character == event.actor:
                        if (state_change.timestamp is not None and event.timestamp is not None and
                            state_change.timestamp >= event.timestamp):
                            state_node_id = node_ids.get(f"{state_change.character} {state_change.state_type}: {state_change.new_value}")
                            if state_node_id:
                                edges.append(ConstraintEdge(
                                    source=event_node_id,
                                    target=state_node_id,
                                    edge_type="causes",
                                    confidence=0.7,
                                ))
        
        # Commitments can enable or prevent events
        for commitment in commitments:
            comm_node_id = node_ids.get(f"{commitment.character} {commitment.commitment_type}: {commitment.content}")
            if comm_node_id:
                for event in events:
                    if event.actor == commitment.character:
                        event_node_id = node_ids.get(f"{event.actor} {event.action}")
                        if event_node_id and event.timestamp and commitment.timestamp:
                            if event.timestamp >= commitment.timestamp:
                                edges.append(ConstraintEdge(
                                    source=comm_node_id,
                                    target=event_node_id,
                                    edge_type="enables",
                                    confidence=0.6,
                                ))
        
        return ConstraintGraph(nodes=nodes, edges=edges)
    
    def _find_source_chunk(self, evidence_text: str, chunks: List[DocumentChunk]) -> Optional[DocumentChunk]:
        """Find the chunk containing the evidence text."""
        evidence_lower = evidence_text.lower()
        for chunk in chunks:
            if evidence_lower in chunk.text.lower():
                return chunk
        return chunks[0] if chunks else None

