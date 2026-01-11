#!/usr/bin/env python3
"""
Setup validation script for Novel-Backstory Consistency Checker.
Checks if all dependencies are installed and configuration is valid.
"""

import sys
from pathlib import Path

def check_dependencies():
    """Check if all required dependencies are installed."""
    print("Checking dependencies...")
    required_packages = [
        ("openai", True),
        ("anthropic", True),
        ("pydantic", True),
        ("pydantic_settings", True),
        ("yaml", True),
        ("numpy", True),
        ("sentence_transformers", True),
        ("sklearn", True),
        ("networkx", True),
        ("click", True),
        ("rich", True),
        ("tqdm", True),
    ]
    
    optional_packages = [
        ("pathway", False),  # Optional - system has fallback logic
    ]
    
    missing_required = []
    missing_optional = []
    
    for package, required in required_packages:
        try:
            if package == "yaml":
                import yaml
            elif package == "sklearn":
                import sklearn
            else:
                __import__(package.replace("-", "_"))
            print(f"  [OK] {package}")
        except ImportError:
            if required:
                print(f"  [MISSING] {package} - NOT INSTALLED (REQUIRED)")
                missing_required.append(package)
            else:
                print(f"  [OPTIONAL] {package} - NOT INSTALLED (optional, system has fallback)")
                missing_optional.append(package)
    
    for package, required in optional_packages:
        try:
            __import__(package.replace("-", "_"))
            print(f"  [OK] {package} (optional)")
        except ImportError:
            print(f"  [OPTIONAL] {package} - NOT INSTALLED (optional, system has fallback)")
            missing_optional.append(package)
    
    if missing_required:
        print(f"\nMissing REQUIRED packages: {', '.join(missing_required)}")
        print("Install with: pip install -r requirements.txt")
        return False
    
    if missing_optional:
        print(f"\nMissing OPTIONAL packages: {', '.join(missing_optional)}")
        print("  Note: System will use fallback logic if optional packages are missing")
    
    print("  All required dependencies installed!\n")
    return True


def check_structure():
    """Check if project structure is correct."""
    print("Checking project structure...")
    
    required_dirs = [
        "src",
        "src/layers",
        "src/models",
        "src/utils",
        "config",
        "data/input",
        "data/output",
    ]
    
    required_files = [
        "main.py",
        "requirements.txt",
        "config/config.yaml",
        "src/utils/config_loader.py",
        "src/utils/llm_client.py",
        "src/utils/text_processing.py",
        "src/models/schemas.py",
        "src/layers/layer1_ingestion.py",
        "src/layers/layer2_novel_understanding.py",
        "src/layers/layer3_backstory_parsing.py",
        "src/layers/layer4_evidence_retrieval.py",
        "src/layers/layer5_reasoning_engine.py",
        "src/layers/layer6_aggregation.py",
        "src/layers/layer7_output.py",
    ]
    
    all_good = True
    
    for dir_path in required_dirs:
        path = Path(dir_path)
        if path.exists() and path.is_dir():
            print(f"  [OK] {dir_path}/")
        else:
            print(f"  [MISSING] {dir_path}/ - MISSING")
            all_good = False
    
    for file_path in required_files:
        path = Path(file_path)
        if path.exists() and path.is_file():
            print(f"  [OK] {file_path}")
        else:
            print(f"  [MISSING] {file_path} - MISSING")
            all_good = False
    
    if all_good:
        print("  Project structure is correct!\n")
    else:
        print("  Project structure is incomplete!\n")
    
    return all_good


def check_config():
    """Check if configuration file exists and is valid."""
    print("Checking configuration...")
    
    config_path = Path("config/config.yaml")
    if not config_path.exists():
        print(f"  ✗ {config_path} - MISSING")
        return False
    
    try:
        import yaml
        with open(config_path, 'r', encoding='utf-8') as f:
            config = yaml.safe_load(f)
        
        required_sections = [
            "llm",
            "pathway",
            "ingestion",
            "novel_understanding",
            "backstory_parsing",
            "retrieval",
            "reasoning",
            "aggregation",
            "output",
            "system",
        ]
        
        for section in required_sections:
            if section in config:
                print(f"  [OK] {section}")
            else:
                print(f"  [MISSING] {section} - MISSING")
                return False
        
        print("  Configuration file is valid!\n")
        return True
    except Exception as e:
        print(f"  ✗ Error loading config: {e}\n")
        return False


def check_imports():
    """Check if all modules can be imported."""
    print("Checking imports...")
    
    # Add src to path
    sys.path.insert(0, str(Path(__file__).parent / "src"))
    
    modules_to_check = [
        ("src.utils.config_loader", "Config"),
        ("src.utils.llm_client", "create_llm_client"),
        ("src.utils.text_processing", "load_text_file"),
        ("src.models.schemas", "DocumentChunk"),
        ("src.layers.layer1_ingestion", "IngestionLayer"),
        ("src.layers.layer2_novel_understanding", "NovelUnderstandingLayer"),
        ("src.layers.layer3_backstory_parsing", "BackstoryParsingLayer"),
        ("src.layers.layer4_evidence_retrieval", "EvidenceRetrievalLayer"),
        ("src.layers.layer5_reasoning_engine", "ReasoningEngine"),
        ("src.layers.layer6_aggregation", "AggregationLayer"),
        ("src.layers.layer7_output", "OutputLayer"),
    ]
    
    all_good = True
    for module_path, class_name in modules_to_check:
        try:
            module = __import__(module_path, fromlist=[class_name])
            getattr(module, class_name)
            print(f"  [OK] {module_path}.{class_name}")
        except Exception as e:
            print(f"  [ERROR] {module_path}.{class_name} - ERROR: {e}")
            all_good = False
    
    if all_good:
        print("  All imports successful!\n")
    else:
        print("  Some imports failed!\n")
    
    return all_good


def check_env_vars():
    """Check if environment variables are set (optional)."""
    print("Checking environment variables (optional)...")
    
    import os
    
    openai_key = os.getenv("OPENAI_API_KEY")
    anthropic_key = os.getenv("ANTHROPIC_API_KEY")
    
    if openai_key:
        print(f"  [OK] OPENAI_API_KEY is set (length: {len(openai_key)})")
    else:
        print("  [WARNING] OPENAI_API_KEY not set (set if using OpenAI)")
    
    if anthropic_key:
        print(f"  [OK] ANTHROPIC_API_KEY is set (length: {len(anthropic_key)})")
    else:
        print("  [WARNING] ANTHROPIC_API_KEY not set (set if using Anthropic)")
    
    if not openai_key and not anthropic_key:
        print("  [WARNING] No API keys found - set one before running the system")
    else:
        print("  [OK] API key(s) found!")
    
    print()
    return True  # Not a hard requirement for validation


def main():
    """Run all validation checks."""
    print("=" * 80)
    print("Novel-Backstory Consistency Checker - Setup Validation")
    print("=" * 80)
    print()
    
    results = []
    
    # Check dependencies
    results.append(("Dependencies", check_dependencies()))
    
    # Check structure
    results.append(("Project Structure", check_structure()))
    
    # Check config
    results.append(("Configuration", check_config()))
    
    # Check imports
    results.append(("Imports", check_imports()))
    
    # Check environment variables (optional)
    results.append(("Environment Variables", check_env_vars()))
    
    # Summary
    print("=" * 80)
    print("Validation Summary")
    print("=" * 80)
    
    critical_checks = results[:4]  # Dependencies, structure, config, imports
    all_critical_passed = all(result[1] for result in critical_checks)
    
    for check_name, passed in results:
        status = "[PASS]" if passed else "[FAIL]"
        print(f"  {check_name}: {status}")
    
    print()
    if all_critical_passed:
        print("[SUCCESS] All critical checks passed! System is ready to use.")
        print("\nNext steps:")
        print("  1. Install dependencies: pip install -r requirements.txt")
        print("  2. Set API key: export OPENAI_API_KEY='your-key'")
        print("  3. Place novel and backstory in data/input/")
        print("  4. Run: python main.py --novel <novel.txt> --backstory <backstory.txt>")
        return 0
    else:
        print("[ERROR] Some critical checks failed. Please fix the issues above.")
        return 1


if __name__ == "__main__":
    sys.exit(main())

