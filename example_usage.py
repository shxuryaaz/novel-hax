#!/usr/bin/env python3
"""
Example usage script for the Novel-Backstory Consistency Checker.

This demonstrates how to use the system programmatically.
"""

import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / "src"))

from src.utils.config_loader import Config
from src.utils.llm_client import create_llm_client
from src.layers import (
    IngestionLayer,
    NovelUnderstandingLayer,
    BackstoryParsingLayer,
    EvidenceRetrievalLayer,
    ReasoningEngine,
    AggregationLayer,
    OutputLayer,
)


def example_run(novel_path: str, backstory_path: str, character_name: str = None):
    """Example of running the complete pipeline."""
    
    print("=" * 80)
    print("Novel-Backstory Consistency Checker - Example Usage")
    print("=" * 80)
    print()
    
    # Load configuration
    print("Loading configuration...")
    config = Config()
    print(f"  LLM Provider: {config.llm.provider}")
    print(f"  LLM Model: {config.llm.model}")
    print()
    
    # Initialize LLM client
    print("Initializing LLM client...")
    try:
        llm_client = create_llm_client(config)
        print("  ✓ LLM client initialized")
    except Exception as e:
        print(f"  ✗ Error: {e}")
        print("  Please set API key:")
        if config.llm.provider == "openai":
            print("    export OPENAI_API_KEY='your-key'")
        elif config.llm.provider == "anthropic":
            print("    export ANTHROPIC_API_KEY='your-key'")
        return
    print()
    
    # Check input files
    novel_file = Path(novel_path)
    backstory_file = Path(backstory_path)
    
    if not novel_file.exists():
        print(f"Error: Novel file not found: {novel_file}")
        return
    
    if not backstory_file.exists():
        print(f"Error: Backstory file not found: {backstory_file}")
        return
    
    print(f"Novel: {novel_file}")
    print(f"Backstory: {backstory_file}")
    if character_name:
        print(f"Character: {character_name}")
    print()
    
    # Run pipeline (same as main.py)
    try:
        # Layer 1: Ingestion
        print("Layer 1: Ingestion...")
        ingestion_layer = IngestionLayer(config, llm_client)
        chunks = ingestion_layer.ingest_novel(novel_file)
        print(f"  ✓ Ingested {len(chunks)} chunks")
        
        # Layer 2: Novel Understanding
        print("Layer 2: Novel Understanding...")
        novel_understanding_layer = NovelUnderstandingLayer(config, llm_client)
        novel_understanding = novel_understanding_layer.understand_novel(chunks)
        print(f"  ✓ Extracted {len(novel_understanding.events)} events")
        print(f"  ✓ Extracted {len(novel_understanding.state_changes)} state changes")
        
        # Layer 3: Backstory Parsing
        print("Layer 3: Backstory Parsing...")
        backstory_text = backstory_file.read_text(encoding='utf-8')
        backstory_parsing_layer = BackstoryParsingLayer(config, llm_client)
        backstory_analysis = backstory_parsing_layer.parse_backstory(backstory_text, character_name)
        print(f"  ✓ Extracted {len(backstory_analysis.atomic_claims)} claims")
        
        # Layer 4: Evidence Retrieval
        print("Layer 4: Evidence Retrieval...")
        evidence_retrieval_layer = EvidenceRetrievalLayer(config, ingestion_layer, novel_understanding)
        evidence_map = evidence_retrieval_layer.retrieve_evidence_for_claims(
            backstory_analysis.atomic_claims,
            novel_understanding.timeline,
        )
        total_evidence = sum(len(segments) for segments in evidence_map.values())
        print(f"  ✓ Retrieved {total_evidence} evidence segments")
        
        # Layer 5: Reasoning
        print("Layer 5: Reasoning...")
        reasoning_engine = ReasoningEngine(config, llm_client)
        claim_results = []
        for claim in backstory_analysis.atomic_claims:
            evidence_segments = evidence_map.get(claim.id, [])
            result = reasoning_engine.validate_claim(claim, evidence_segments, novel_understanding)
            claim_results.append(result)
        print(f"  ✓ Validated {len(claim_results)} claims")
        
        # Layer 6: Aggregation
        print("Layer 6: Aggregation...")
        aggregation_layer = AggregationLayer(config)
        final_result = aggregation_layer.aggregate_results(claim_results)
        print(f"  ✓ Final label: {final_result.label}")
        print(f"  ✓ Confidence: {final_result.confidence:.2%}")
        
        # Layer 7: Output
        print("Layer 7: Output...")
        output_layer = OutputLayer(config)
        csv_path, json_path = output_layer.write_results(final_result, novel_file, backstory_file)
        print(f"  ✓ Written CSV: {csv_path}")
        print(f"  ✓ Written JSON: {json_path}")
        
        print()
        print("=" * 80)
        print("Pipeline completed successfully!")
        print("=" * 80)
        output_layer.print_summary(final_result)
        
    except KeyboardInterrupt:
        print("\nInterrupted by user.")
    except Exception as e:
        print(f"\nError during processing: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    # Example usage - modify paths as needed
    if len(sys.argv) < 3:
        print("Usage: python example_usage.py <novel.txt> <backstory.txt> [character_name]")
        print("\nExample:")
        print("  python example_usage.py data/input/novel.txt data/input/backstory.txt")
        print("  python example_usage.py data/input/novel.txt data/input/backstory.txt \"Alice\"")
        sys.exit(1)
    
    novel_path = sys.argv[1]
    backstory_path = sys.argv[2]
    character_name = sys.argv[3] if len(sys.argv) > 3 else None
    
    example_run(novel_path, backstory_path, character_name)

