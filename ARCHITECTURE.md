# System Architecture

## Overview

The Novel-Backstory Consistency Checker implements a **7-layer architecture** designed for production-style research systems. Each layer has a specific responsibility and communicates through well-defined interfaces.

## Architecture Diagram

```
┌─────────────────────────────────────────────────────────────┐
│                     INPUT                                    │
│  ┌──────────────┐              ┌──────────────┐            │
│  │  Novel.txt   │              │ Backstory.txt│            │
│  │ (100k+ words)│              │  (character) │            │
│  └──────────────┘              └──────────────┘            │
└─────────────────────────────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────┐
│ LAYER 1: INGESTION                                          │
│  • Load novel from .txt                                     │
│  • Detect chapters (regex patterns)                         │
│  • Split into overlapping chunks                            │
│  • Generate embeddings (sentence-transformers)              │
│  • Store in Pathway-compatible structure                    │
│    - Document store (metadata)                              │
│    - Vector store (embeddings)                              │
└─────────────────────────────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────┐
│ LAYER 2: NOVEL UNDERSTANDING                                │
│  • Extract events: (actor, action, target, outcome)         │
│  • Extract state changes: beliefs, goals, fears             │
│  • Extract commitments: promises, rules, actions            │
│  • Build timeline: chronological ordering                   │
│  • Build constraint graph: causal relationships             │
└─────────────────────────────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────┐
│ LAYER 3: BACKSTORY PARSING                                  │
│  • Parse into atomic claims                                 │
│  • Extract implied constraints                              │
│  • Extract expected behaviors                               │
│  • Categorize claims: fact, constraint, behavior, etc.      │
│  • Identify main character                                  │
└─────────────────────────────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────┐
│ LAYER 4: EVIDENCE RETRIEVAL                                 │
│  • For each claim:                                          │
│    - Query Pathway store (semantic search)                  │
│    - Retrieve top-k segments                                │
│    - Filter by similarity threshold                         │
│    - Group by timeline order                                │
└─────────────────────────────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────┐
│ LAYER 5: REASONING ENGINE                                   │
│  • For each claim:                                          │
│    - Rule-based checks (direct contradictions)              │
│    - LLM reasoning (structured JSON output)                 │
│    - Detect contradiction types:                            │
│      * Direct contradiction                                 │
│      * Causal impossibility                                 │
│      * Behavioral mismatch                                  │
│    - Generate rationale                                     │
└─────────────────────────────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────┐
│ LAYER 6: AGGREGATION                                        │
│  • Check for hard contradictions (above threshold)          │
│  • Weighted scoring based on contradiction types            │
│  • Final label determination:                               │
│    - 0 if hard contradiction found                          │
│    - 1 if weighted score >= threshold                       │
│  • Generate overall rationale                               │
└─────────────────────────────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────┐
│ LAYER 7: OUTPUT                                             │
│  • Write results.csv (summary table)                        │
│  • Write rationale.json (detailed analysis)                 │
│  • Include claim-level results (optional)                   │
│  • Include evidence segments (optional)                     │
└─────────────────────────────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────┐
│                     OUTPUT                                   │
│  ┌──────────────┐              ┌──────────────┐            │
│  │ results.csv  │              │rationale.json│            │
│  │  (label: 0/1)│              │ (evidence)   │            │
│  └──────────────┘              └──────────────┘            │
└─────────────────────────────────────────────────────────────┘
```

## Layer Details

### Layer 1: Ingestion (`layer1_ingestion.py`)

**Purpose**: Load and preprocess the novel text for downstream processing.

**Key Components**:
- `IngestionLayer`: Main class
- Document chunking with overlap
- Chapter detection (regex patterns)
- Embedding generation (sentence-transformers)
- Pathway-compatible storage structure

**Input**: Path to novel text file (.txt)
**Output**: List of `DocumentChunk` objects with embeddings and metadata

**Dependencies**:
- `pathway` (optional, for production)
- `sentence-transformers` (for embeddings)
- `text_processing` utilities

---

### Layer 2: Novel Understanding (`layer2_novel_understanding.py`)

**Purpose**: Extract comprehensive understanding from the novel.

**Key Components**:
- Event extraction: (actor, action, target, outcome) via LLM
- State change extraction: beliefs, goals, fears, commitments
- Timeline construction: chronological ordering
- Constraint graph: causal relationships and dependencies

**Input**: List of `DocumentChunk` objects
**Output**: `NovelUnderstanding` object containing:
- `events`: List of `NovelEvent`
- `state_changes`: List of `StateChange`
- `commitments`: List of `Commitment`
- `timeline`: List of `TimelineEntry`
- `constraint_graph`: `ConstraintGraph`

**Dependencies**:
- LLM client (OpenAI/Anthropic)
- Structured JSON extraction

---

### Layer 3: Backstory Parsing (`layer3_backstory_parsing.py`)

**Purpose**: Parse backstory into structured, testable claims.

**Key Components**:
- Atomic claim extraction via LLM
- Constraint identification
- Expected behavior extraction
- Character identification

**Input**: Backstory text string
**Output**: `BackstoryAnalysis` object containing:
- `atomic_claims`: List of `AtomicClaim`
- `implied_constraints`: List of strings
- `expected_behaviors`: List of strings
- `main_character`: Optional string

**Dependencies**:
- LLM client for parsing
- Claim type categorization

---

### Layer 4: Evidence Retrieval (`layer4_evidence_retrieval.py`)

**Purpose**: Retrieve relevant evidence segments for each claim.

**Key Components**:
- Semantic search via embeddings (cosine similarity)
- Top-k retrieval per claim
- Similarity threshold filtering
- Timeline-ordered grouping

**Input**: 
- List of `AtomicClaim` objects
- `IngestionLayer` instance
- Optional `NovelUnderstanding` for timeline

**Output**: Dictionary mapping `claim_id` to list of `EvidenceSegment` objects

**Dependencies**:
- `IngestionLayer` for search functionality
- Embedding similarity computation

---

### Layer 5: Reasoning Engine (`layer5_reasoning_engine.py`)

**Purpose**: Validate claims against evidence and detect contradictions.

**Key Components**:
- Rule-based checks (direct negation detection)
- LLM-based reasoning (structured JSON output)
- Contradiction type classification:
  - Direct contradiction
  - Causal impossibility
  - Behavioral mismatch
- Rationale generation

**Input**:
- `AtomicClaim` object
- List of `EvidenceSegment` objects
- Optional `NovelUnderstanding` for context

**Output**: `ClaimValidationResult` containing:
- `is_compatible`: Boolean
- `confidence`: Float (0.0-1.0)
- `contradictions`: List of `ContradictionEvidence`
- `supporting_evidence`: List of `EvidenceSegment`
- `rationale`: String

**Dependencies**:
- LLM client for reasoning
- Rule-based logic

---

### Layer 6: Aggregation (`layer6_aggregation.py`)

**Purpose**: Combine claim validation results into final label.

**Key Components**:
- Hard contradiction detection (above threshold)
- Weighted scoring based on contradiction types
- Final label determination (binary: 0/1)
- Overall rationale generation

**Input**: List of `ClaimValidationResult` objects
**Output**: `FinalResult` containing:
- `label`: 0 or 1
- `confidence`: Float (0.0-1.0)
- `total_claims`: Integer
- `compatible_claims`: Integer
- `contradictory_claims`: Integer
- `has_hard_contradiction`: Boolean
- `weighted_score`: Optional float
- `overall_rationale`: String
- `claim_results`: List of `ClaimValidationResult`

**Algorithm**:
1. Check for hard contradictions (confidence >= threshold)
2. If hard contradiction found → label = 0
3. Otherwise, calculate weighted score:
   - Weight claims by contradiction type severity
   - Compute weighted average of compatibility scores
4. Compare weighted score to threshold:
   - If score >= threshold → label = 1
   - Else → label = 0

---

### Layer 7: Output (`layer7_output.py`)

**Purpose**: Write results to files in standardized formats.

**Key Components**:
- CSV output (summary table)
- JSON output (detailed rationale)
- Optional claim-level details
- Optional evidence segments

**Input**: `FinalResult` object
**Output**: 
- CSV file: `results.csv`
- JSON file: `rationale.json`

**CSV Format**:
```csv
timestamp,novel_path,backstory_path,label,confidence,total_claims,...
```

**JSON Format**:
```json
{
  "metadata": {...},
  "final_result": {...},
  "claim_results": [...]
}
```

## Data Flow

1. **Novel text** → Layer 1 → Chunks with embeddings
2. **Chunks** → Layer 2 → Events, states, timeline, graph
3. **Backstory text** → Layer 3 → Atomic claims
4. **Claims + Novel understanding** → Layer 4 → Evidence segments per claim
5. **Claims + Evidence** → Layer 5 → Validation results per claim
6. **Validation results** → Layer 6 → Final label and score
7. **Final result** → Layer 7 → CSV and JSON files

## Configuration

All layers are configured via `config/config.yaml`:
- LLM settings (provider, model, API key)
- Pathway settings (chunk size, overlap, dimensions)
- Retrieval settings (top-k, similarity threshold)
- Aggregation settings (weights, thresholds)
- Output settings (paths, inclusion flags)

## Design Principles

1. **Modularity**: Each layer is independent and can be tested/developed separately
2. **Type Safety**: All data structures use Pydantic models for validation
3. **Configurability**: All behavior is config-driven, no hardcoded values
4. **Determinism**: Random seed set for reproducible results
5. **Extensibility**: Easy to add new checks, extraction methods, or output formats
6. **Production-Ready**: Error handling, logging, validation at each layer

## Extension Points

1. **Custom Extraction**: Override methods in Layer 2 for custom event/state extraction
2. **Custom Retrieval**: Extend Layer 4 with domain-specific search strategies
3. **Custom Reasoning**: Add rules in Layer 5 for domain-specific logic
4. **Custom Aggregation**: Modify Layer 6 for alternative scoring algorithms
5. **Custom Output**: Extend Layer 7 for additional output formats

## Performance Considerations

- **Batch Processing**: Layer 2 processes chunks in batches for efficiency
- **Embedding Caching**: Layer 1 caches embeddings to avoid recomputation
- **Similarity Search**: Layer 4 uses efficient cosine similarity computation
- **LLM Usage**: Structured JSON outputs minimize token usage
- **Memory Management**: Large novels are chunked to manage memory

## Testing Strategy

Each layer can be tested independently:
- Unit tests for individual methods
- Integration tests for layer interactions
- End-to-end tests for full pipeline
- Mock LLM responses for deterministic testing

