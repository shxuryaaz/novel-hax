# Novel-Backstory Consistency Checker

Production-style research system for validating character backstory consistency against full-length novels (100k+ words).

## Overview

This system determines whether a hypothetical character backstory is causally and logically consistent with a given novel. It outputs a binary label (1 = consistent, 0 = inconsistent) along with evidence-based rationale.

**This is NOT:**
- Summarization
- Story generation
- Simple RAG

**This IS:**
- Long-context reasoning
- Constraint tracking
- Cause → effect validation
- Production-grade research system

## Architecture

The system implements a 7-layer architecture:

1. **Layer 1: Ingestion** - Load novel from .txt, chunk with overlap, store in Pathway (document + vector stores)
2. **Layer 2: Novel Understanding** - Extract events, state changes, commitments; build timeline and constraint graph
3. **Layer 3: Backstory Parsing** - Parse backstory into atomic claims, constraints, expected behaviors
4. **Layer 4: Evidence Retrieval** - Query Pathway store for relevant segments per claim (top-k with timeline grouping)
5. **Layer 5: Reasoning Engine** - Validate claims via rule checks + LLM reasoning (contradiction detection)
6. **Layer 6: Aggregation** - Combine claim results with weighted scoring → final label
7. **Layer 7: Output** - Write results.csv and rationale.json

## Requirements

- Python 3.9+
- LLM API key (OpenAI or Anthropic)
- 8GB+ RAM recommended for large novels

## Installation

```bash
# Clone or navigate to project directory
cd kgphackahon

# Create virtual environment (recommended)
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

## Configuration

### Environment Variables

Set your LLM API key:

```bash
# For OpenAI
export OPENAI_API_KEY='your-openai-api-key'

# For Anthropic
export ANTHROPIC_API_KEY='your-anthropic-api-key'
```

### Configuration File

Edit `config/config.yaml` to customize:
- LLM provider and model
- Pathway settings (chunk size, overlap, vector dimensions)
- Retrieval parameters (top-k, similarity threshold)
- Aggregation thresholds and weights
- Output paths

## Usage

### Basic Usage

```bash
python main.py --novel <novel.txt> --backstory <backstory.txt>
```

### With Character Name

```bash
python main.py --novel novel.txt --backstory backstory.txt --character "Alice"
```

### With Custom Config

```bash
python main.py --novel novel.txt --backstory backstory.txt --config config/custom_config.yaml
```

### With Custom Output Directory

```bash
python main.py --novel novel.txt --backstory backstory.txt --output-dir results/
```

### Verbose Output

```bash
python main.py --novel novel.txt --backstory backstory.txt --verbose
```

### Full Example

```bash
python main.py \
  --novel data/input/moby_dick.txt \
  --backstory data/input/captain_ahab_backstory.txt \
  --character "Captain Ahab" \
  --config config/config.yaml \
  --output-dir data/output \
  --verbose
```

## Input Format

### Novel File (`novel.txt`)
- Plain text file (.txt)
- Full novel text (100k+ words supported)
- Chapter detection: Supports common patterns like "Chapter 1", "Chapter I", "1. Title"
- UTF-8 encoding

### Backstory File (`backstory.txt`)
- Plain text file (.txt)
- Hypothetical backstory for a central character
- Can be a few paragraphs or several pages
- UTF-8 encoding

Example backstory:
```
Alice was born into a wealthy merchant family in London. Her father died when she was ten, leaving her mother to manage the family business. Alice developed a deep fear of financial instability and a strong commitment to never relying on others for money. She trained as an accountant and vowed to always maintain complete financial independence.
```

## Output Format

### CSV Output (`results.csv`)

Contains summary row and optional per-claim details:

```csv
timestamp,novel_path,backstory_path,label,confidence,total_claims,compatible_claims,contradictory_claims,has_hard_contradiction,weighted_score
2026-01-10T22:00:00,novel.txt,backstory.txt,1,0.85,12,10,2,0,0.82
```

### JSON Output (`rationale.json`)

Detailed structured output with:

```json
{
  "metadata": {
    "timestamp": "2026-01-10T22:00:00",
    "novel_path": "novel.txt",
    "backstory_path": "backstory.txt",
    "config": {...}
  },
  "final_result": {
    "label": 1,
    "confidence": 0.85,
    "total_claims": 12,
    "compatible_claims": 10,
    "contradictory_claims": 2,
    "has_hard_contradiction": false,
    "weighted_score": 0.82,
    "overall_rationale": "..."
  },
  "claim_results": [
    {
      "claim_id": "...",
      "is_compatible": true,
      "confidence": 0.9,
      "rationale": "...",
      "contradictions": [...],
      "supporting_evidence": [...]
    }
  ]
}
```

## Exit Codes

- `0`: Backstory is consistent (label = 1)
- `1`: Backstory is inconsistent (label = 0) or error occurred

## System Architecture Details

### Layer 1: Ingestion
- Loads novel from .txt file
- Detects chapters using regex patterns
- Splits into overlapping chunks (configurable size/overlap)
- Generates embeddings using sentence-transformers
- Stores in Pathway-compatible structure (in-memory for now)

### Layer 2: Novel Understanding
- **Event Extraction**: (actor, action, target, outcome) tuples via LLM
- **State Changes**: Beliefs, goals, fears, commitments over time
- **Timeline**: Unified chronological ordering of all events/changes
- **Constraint Graph**: Directed graph of causal relationships and dependencies

### Layer 3: Backstory Parsing
- Breaks backstory into atomic, testable claims
- Extracts implied constraints and rules
- Identifies expected behaviors/patterns
- Categorizes claims: fact, constraint, behavior, relationship, trait, event

### Layer 4: Evidence Retrieval
- Semantic search via embeddings (cosine similarity)
- Top-k retrieval per claim
- Timeline-ordered grouping
- Similarity threshold filtering

### Layer 5: Reasoning Engine
- **Rule-based checks**: Direct negation detection, keyword matching
- **LLM reasoning**: Structured JSON output for contradiction detection
- **Contradiction types**: Direct, causal impossibility, behavioral mismatch
- Validates each claim against retrieved evidence

### Layer 6: Aggregation
- Checks for hard contradictions (above threshold)
- Weighted scoring based on contradiction types
- Final label: 0 if hard contradiction, else threshold-based
- Generates comprehensive rationale

### Layer 7: Output
- CSV for programmatic access
- JSON for detailed analysis
- Configurable evidence inclusion
- Human-readable summaries

## Configuration Options

Key configuration parameters in `config/config.yaml`:

### LLM Settings
- `llm.provider`: "openai" or "anthropic"
- `llm.model`: Model name (e.g., "gpt-4-turbo-preview", "claude-3-5-sonnet-20241022")
- `llm.temperature`: 0.0 (deterministic)

### Pathway Settings
- `pathway.chunk_size`: 1000 (characters)
- `pathway.chunk_overlap`: 200 (characters)
- `pathway.vector_dim`: 1536 (embedding dimension)

### Retrieval Settings
- `retrieval.top_k`: 10 (segments per claim)
- `retrieval.similarity_threshold`: 0.7

### Aggregation Settings
- `aggregation.final_threshold`: 0.5 (compatibility threshold)
- `aggregation.hard_contradiction_threshold`: 1.0
- `aggregation.claim_weights`: Per-contradiction-type weights

## Testing

### Quick Test

```bash
# 1. Validate setup
python validate_setup.py

# 2. Run automated tests
python run_tests.py

# 3. Test with sample data
python main.py --novel data/input/test_novel.txt --backstory data/input/test_backstory.txt --verbose
```

### Test Files

Sample test data is provided in `data/input/`:
- `test_novel.txt` - Sample novel excerpt (~800 words)
- `test_backstory.txt` - Consistent backstory (should return label = 1)
- `test_backstory_inconsistent.txt` - Inconsistent backstory (should return label = 0)

### Test Scenarios

**Consistent Backstory Test:**
```bash
python main.py --novel data/input/test_novel.txt --backstory data/input/test_backstory.txt --character "Alice" --verbose
```
Expected: Label = 1 (consistent)

**Inconsistent Backstory Test:**
```bash
python main.py --novel data/input/test_novel.txt --backstory data/input/test_backstory_inconsistent.txt --character "Alice" --verbose
```
Expected: Label = 0 (inconsistent)

See `TESTING.md` for comprehensive testing guide.

## Troubleshooting

### API Key Errors
```bash
Error initializing LLM client: API key not provided
```
**Solution**: Set environment variable:
```bash
export OPENAI_API_KEY='your-key'
```

### Out of Memory
For very large novels (>500k words), consider:
- Reducing `pathway.chunk_size`
- Reducing `retrieval.top_k`
- Using a model with smaller context window

### No Evidence Retrieved
If `retrieval.similarity_threshold` is too high, lower it in config:
```yaml
retrieval:
  similarity_threshold: 0.5  # Lower threshold
```

### Import Errors
Ensure all dependencies are installed:
```bash
pip install -r requirements.txt
```

## Development

### Project Structure

```
kgphackahon/
├── main.py                 # CLI entry point
├── requirements.txt        # Python dependencies
├── README.md              # This file
├── config/
│   └── config.yaml        # Configuration file
├── src/
│   ├── models/            # Pydantic schemas
│   │   └── schemas.py
│   ├── utils/             # Utilities
│   │   ├── config_loader.py
│   │   ├── llm_client.py
│   │   └── text_processing.py
│   └── layers/            # 7-layer architecture
│       ├── layer1_ingestion.py
│       ├── layer2_novel_understanding.py
│       ├── layer3_backstory_parsing.py
│       ├── layer4_evidence_retrieval.py
│       ├── layer5_reasoning_engine.py
│       ├── layer6_aggregation.py
│       └── layer7_output.py
├── data/
│   ├── input/             # Input novels and backstories
│   └── output/            # Output results
└── tests/                 # Test files
```

### Adding Custom Logic

Each layer is modular and can be extended:

1. **Custom Event Extraction**: Modify `Layer2NovelUnderstanding._extract_events()`
2. **Custom Retrieval**: Extend `Layer4EvidenceRetrieval.retrieve_evidence()`
3. **Custom Reasoning**: Add rules in `Layer5ReasoningEngine._rule_based_check()`

## Performance

- **Processing time**: ~5-10 minutes per novel (varies by size and LLM)
- **Memory usage**: ~2-4GB for 200k word novel
- **API costs**: Varies by LLM provider and model

## Limitations

- Currently uses in-memory Pathway structures (not full Pathway server)
- Requires LLM API access (OpenAI/Anthropic)
- Processing time scales with novel length
- Accuracy depends on LLM quality and prompt design

## Citation

If you use this system in research, please cite appropriately.

## License

[Specify your license here]

## Contact

[Your contact information]

---

**Built for Kharagpur Data Science Hackathon 2026 (Track A)**

