# Testing Guide

## Quick Test

### 1. Validate Setup First

```bash
python validate_setup.py
```

This checks:
- All dependencies installed
- Project structure correct
- Configuration valid
- Imports working
- Environment variables set (optional)

### 2. Test with Sample Data

We'll create sample test files next. Then run:

```bash
# Basic test
python main.py --novel data/input/test_novel.txt --backstory data/input/test_backstory.txt --verbose

# With character name
python main.py --novel data/input/test_novel.txt --backstory data/input/test_backstory.txt --character "Alice" --verbose
```

### 3. Check Results

Results will be in `data/output/`:
- `results.csv` - Summary
- `rationale.json` - Detailed analysis

## Test Data Creation

### Option 1: Use Provided Sample Files

See `data/input/test_*.txt` files (created below).

### Option 2: Create Your Own Test Data

**Minimal Novel (`test_novel.txt`):**
- At least 1000 words for meaningful testing
- Can be a short story or excerpt
- Should have clear character actions

**Sample Backstory (`test_backstory.txt`):**
- 1-3 paragraphs
- Describes a character's background
- Should be testable against the novel

## Testing Scenarios

### Scenario 1: Consistent Backstory (Should return label = 1)

**Novel excerpt:**
```
Alice worked as an accountant for ten years. She never borrowed money from anyone. When her friend offered to lend her funds, Alice politely declined, saying she preferred to manage her own finances independently.
```

**Backstory:**
```
Alice was born into a wealthy merchant family. Her father died when she was ten, leaving her mother to manage the business. Alice developed a deep fear of financial instability and vowed to always maintain complete financial independence.
```

**Expected:** Label = 1 (consistent)

### Scenario 2: Inconsistent Backstory (Should return label = 0)

**Novel excerpt:**
```
Bob was terrified of water. He had never learned to swim and avoided beaches and pools. When his friends invited him to the lake, Bob made excuses to stay home.
```

**Backstory:**
```
Bob was an Olympic swimming champion. He won gold medals in multiple events and spent his summers teaching children to swim at the local pool.
```

**Expected:** Label = 0 (inconsistent - direct contradiction)

## Unit Testing (For Developers)

Create unit tests in `tests/` directory:

```python
# tests/test_layer1.py
import unittest
from pathlib import Path
from src.layers.layer1_ingestion import IngestionLayer
from src.utils.config_loader import Config

class TestIngestionLayer(unittest.TestCase):
    def setUp(self):
        self.config = Config()
        self.layer = IngestionLayer(self.config)
    
    def test_chunk_text(self):
        # Test chunking functionality
        pass
```

Run tests:
```bash
python -m pytest tests/
```

## Integration Testing

Test the full pipeline:

```bash
python example_usage.py data/input/test_novel.txt data/input/test_backstory.txt
```

## Performance Testing

For large novels (100k+ words):

```bash
# Monitor memory usage
python main.py --novel large_novel.txt --backstory backstory.txt --verbose

# Time the execution
time python main.py --novel large_novel.txt --backstory backstory.txt
```

## API Testing

Test LLM integration:

```python
from src.utils.llm_client import create_llm_client
from src.utils.config_loader import Config

config = Config()
client = create_llm_client(config)

# Test basic call
response = client.call("Say hello", system_prompt="You are helpful.")
print(response)

# Test structured call
schema = {"type": "object", "properties": {"name": {"type": "string"}}}
result = client.call_structured(
    "Return a JSON object with name='test'",
    "Return valid JSON",
    schema
)
print(result)
```

## Debugging Tips

### Enable Verbose Mode
```bash
python main.py --novel novel.txt --backstory backstory.txt --verbose
```

### Check Configuration
```python
from src.utils.config_loader import Config
config = Config()
print(config.to_dict())
```

### Test Individual Layers

```python
# Test Layer 1
from src.layers import IngestionLayer
from src.utils.config_loader import Config

config = Config()
layer = IngestionLayer(config)
chunks = layer.ingest_novel(Path("novel.txt"))
print(f"Ingested {len(chunks)} chunks")
```

### Common Issues

1. **API Key Error**
   - Solution: Set `export OPENAI_API_KEY='your-key'`

2. **No Evidence Retrieved**
   - Solution: Lower `retrieval.similarity_threshold` in config

3. **Out of Memory**
   - Solution: Reduce `pathway.chunk_size` in config

4. **Import Errors**
   - Solution: Run `pip install -r requirements.txt`

## Validation Checklist

Before submission, verify:

- [ ] `python validate_setup.py` passes all checks
- [ ] Can run with sample data
- [ ] Results are written to output directory
- [ ] CSV and JSON outputs are valid
- [ ] Label is 0 or 1
- [ ] Rationale is generated
- [ ] No errors in verbose mode
- [ ] All 7 layers execute successfully
