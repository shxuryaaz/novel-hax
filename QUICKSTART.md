# Quick Start Guide

## 1. Installation

```bash
# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

## 2. Set API Key

```bash
# For OpenAI
export OPENAI_API_KEY='your-openai-api-key'

# OR for Anthropic
export ANTHROPIC_API_KEY='your-anthropic-api-key'
```

Update `config/config.yaml` to set the provider:
```yaml
llm:
  provider: "openai"  # or "anthropic"
  model: "gpt-4-turbo-preview"
```

## 3. Prepare Input Files

Place your novel and backstory in `data/input/`:

```bash
# Example structure
data/input/
  ├── novel.txt          # Your novel text file (100k+ words)
  └── backstory.txt      # Character backstory
```

### Example Backstory (`backstory.txt`):

```
Alice was born into a wealthy merchant family in London. Her father died when she was ten, leaving her mother to manage the family business. Alice developed a deep fear of financial instability and a strong commitment to never relying on others for money. She trained as an accountant and vowed to always maintain complete financial independence.
```

## 4. Run the System

### Basic Usage:
```bash
python main.py --novel data/input/novel.txt --backstory data/input/backstory.txt
```

### With Character Name:
```bash
python main.py --novel data/input/novel.txt --backstory data/input/backstory.txt --character "Alice"
```

### With Verbose Output:
```bash
python main.py --novel data/input/novel.txt --backstory data/input/backstory.txt --verbose
```

## 5. Check Results

Results will be written to:
- `data/output/results.csv` - Summary table
- `data/output/rationale.json` - Detailed analysis

### Example Output:

```csv
timestamp,novel_path,backstory_path,label,confidence,total_claims,compatible_claims,contradictory_claims,has_hard_contradiction,weighted_score
2026-01-10T22:00:00,novel.txt,backstory.txt,1,0.85,12,10,2,0,0.82
```

**Label 1** = Backstory is consistent  
**Label 0** = Backstory is inconsistent

## Troubleshooting

### "API key not provided"
- Set environment variable: `export OPENAI_API_KEY='your-key'`
- Or update `config/config.yaml` with `api_key: "your-key"`

### "Module not found"
- Ensure virtual environment is activated
- Run: `pip install -r requirements.txt`

### No evidence retrieved
- Lower `retrieval.similarity_threshold` in `config/config.yaml`
- Try: `similarity_threshold: 0.5`

### Out of memory
- Reduce `pathway.chunk_size` in config
- Reduce `retrieval.top_k` in config

## Next Steps

- Read full documentation in `README.md`
- Customize `config/config.yaml` for your needs
- See `example_usage.py` for programmatic usage

