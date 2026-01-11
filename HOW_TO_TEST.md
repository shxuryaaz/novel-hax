# How to Test - Quick Reference

## Step 1: Validate Setup (No API Key Required)

```bash
python validate_setup.py
```

This checks:
- ✅ Dependencies installed
- ✅ Project structure correct
- ✅ Configuration valid
- ✅ All imports working

**Expected:** All checks pass

---

## Step 2: Run Automated Test Suite (API Key Required)

```bash
python run_tests.py
```

This runs:
1. Setup validation
2. Module import tests
3. Basic system run with consistent backstory (label = 1 expected)
4. Inconsistent backstory test (label = 0 expected)

**Expected:** Tests pass or skip (skipping is OK if API key not set)

---

## Step 3: Manual Test with Sample Data

### Test 1: Consistent Backstory (Should return label = 1)

```bash
python main.py \
  --novel data/input/test_novel.txt \
  --backstory data/input/test_backstory.txt \
  --character "Alice" \
  --verbose
```

**Expected Output:**
- Label: 1 (consistent)
- Confidence: > 0.5
- Results written to `data/output/results.csv` and `data/output/rationale.json`

**Check Results:**
```bash
# View CSV summary
cat data/output/results.csv

# View JSON details
cat data/output/rationale.json | python -m json.tool
```

### Test 2: Inconsistent Backstory (Should return label = 0)

```bash
python main.py \
  --novel data/input/test_novel.txt \
  --backstory data/input/test_backstory_inconsistent.txt \
  --character "Alice" \
  --verbose \
  --output-dir data/output_test2
```

**Expected Output:**
- Label: 0 (inconsistent)
- Contradictions detected
- Results written to `data/output_test2/`

---

## Step 4: Test with Your Own Data

### Prepare Your Files

1. **Novel file:** Place your novel text in `data/input/my_novel.txt`
2. **Backstory file:** Place backstory in `data/input/my_backstory.txt`

### Run Test

```bash
python main.py \
  --novel data/input/my_novel.txt \
  --backstory data/input/my_backstory.txt \
  --character "CharacterName" \
  --verbose
```

---

## What to Check

### ✅ Success Indicators

1. **No Errors:** System runs without exceptions
2. **Output Files Created:**
   - `data/output/results.csv` exists
   - `data/output/rationale.json` exists

3. **Valid Results:**
   - CSV has header row and data row
   - JSON is valid and parseable
   - Label is 0 or 1
   - Confidence is between 0.0 and 1.0
   - Rationale is generated

4. **Verbose Output Shows:**
   - All 7 layers execute
   - Layer progress messages
   - Final summary printed

### ⚠️ Common Issues

**Issue:** "API key not provided"
- **Fix:** Set `export OPENAI_API_KEY='your-key'` or `export ANTHROPIC_API_KEY='your-key'`

**Issue:** "No evidence retrieved"
- **Fix:** Lower `retrieval.similarity_threshold` in `config/config.yaml` (try 0.5)

**Issue:** "Module not found"
- **Fix:** Run `pip install -r requirements.txt`

**Issue:** "File not found"
- **Fix:** Check file paths are correct and files exist

---

## Quick Test Commands

```bash
# 1. Validate (fastest, no API needed)
python validate_setup.py

# 2. Test imports (fast, no API needed)
python -c "from src.utils.config_loader import Config; print('OK')"

# 3. Full test (slow, needs API)
python main.py --novel data/input/test_novel.txt --backstory data/input/test_backstory.txt --verbose

# 4. Automated tests (slow, needs API)
python run_tests.py
```

---

## Expected Test Results

### test_novel.txt + test_backstory.txt (Consistent)

- **Label:** 1
- **Reason:** Backstory describes Alice's financial independence vow, which matches the novel's narrative
- **Confidence:** Should be > 0.5
- **Contradictions:** Should be minimal or none

### test_novel.txt + test_backstory_inconsistent.txt (Inconsistent)

- **Label:** 0
- **Reason:** Backstory says Alice was poor and dependent, but novel shows her as financially independent accountant
- **Confidence:** Should be lower
- **Contradictions:** Should detect direct contradictions

---

## Testing Checklist

Before submission, verify:

- [ ] `python validate_setup.py` passes all checks
- [ ] Can import all modules without errors
- [ ] Test with consistent backstory returns label = 1
- [ ] Test with inconsistent backstory returns label = 0
- [ ] Output files are created correctly
- [ ] CSV is readable and valid
- [ ] JSON is parseable and has required fields
- [ ] Rationale is generated and meaningful
- [ ] Verbose mode shows all layers executing
- [ ] No errors or exceptions during execution

---

## Performance Notes

- **Small test (800 words):** ~30-60 seconds
- **Medium novel (50k words):** ~5-10 minutes
- **Large novel (200k words):** ~15-30 minutes

Time depends on:
- LLM provider (OpenAI vs Anthropic)
- Model used
- Novel length
- Number of claims extracted

---

## Debug Mode

For detailed debugging:

```bash
# Enable verbose mode
python main.py --novel novel.txt --backstory backstory.txt --verbose

# Check configuration
python -c "from src.utils.config_loader import Config; import json; print(json.dumps(Config().to_dict(), indent=2))"

# Test individual layer
python -c "
from src.utils.config_loader import Config
from src.layers import IngestionLayer
config = Config()
layer = IngestionLayer(config)
print('Layer initialized successfully')
"
```

---

For more details, see `TESTING.md`.
