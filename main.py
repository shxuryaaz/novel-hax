#!/usr/bin/env python3
"""
Main CLI for Novel-Backstory Consistency Checker.

Usage:
    python main.py --novel <novel.txt> --backstory <backstory.txt> [OPTIONS]
"""

import sys
import argparse
from pathlib import Path
from typing import Optional

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / "src"))

from src.utils.config_loader import Config
from src.utils.llm_client import create_llm_client, LLMClient
from src.layers import (
    IngestionLayer,
    NovelUnderstandingLayer,
    BackstoryParsingLayer,
    EvidenceRetrievalLayer,
    ReasoningEngine,
    AggregationLayer,
    OutputLayer,
)


def main():
    """Main entry point for CLI."""
    parser = argparse.ArgumentParser(
        description="Novel-Backstory Consistency Checker",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python main.py --novel novel.txt --backstory backstory.txt
  python main.py --novel novel.txt --backstory backstory.txt --character "Alice"
  python main.py --novel novel.txt --backstory backstory.txt --config config/config.yaml --output results/
        """,
    )
    
    # Required arguments
    parser.add_argument(
        "--novel",
        type=str,
        required=True,
        help="Path to novel text file (.txt)",
    )
    parser.add_argument(
        "--backstory",
        type=str,
        required=True,
        help="Path to backstory text file (.txt)",
    )
    
    # Optional arguments
    parser.add_argument(
        "--character",
        type=str,
        default=None,
        help="Name of central character (optional, will be extracted if not provided)",
    )
    parser.add_argument(
        "--config",
        type=str,
        default=None,
        help="Path to configuration YAML file (default: config/config.yaml)",
    )
    parser.add_argument(
        "--output-dir",
        type=str,
        default=None,
        help="Output directory for results (default: from config)",
    )
    parser.add_argument(
        "--verbose",
        action="store_true",
        help="Enable verbose output",
    )
    
    args = parser.parse_args()
    
    # Validate input files
    novel_path = Path(args.novel)
    backstory_path = Path(args.backstory)
    
    if not novel_path.exists():
        print(f"Error: Novel file not found: {novel_path}", file=sys.stderr)
        sys.exit(1)
    
    if not backstory_path.exists():
        print(f"Error: Backstory file not found: {backstory_path}", file=sys.stderr)
        sys.exit(1)
    
    # Load configuration
    config_path = Path(args.config) if args.config else None
    config = Config(config_path)
    
    # Override output directory if provided
    if args.output_dir:
        output_dir = Path(args.output_dir)
        config.output.csv_path = str(output_dir / "results.csv")
        config.output.rationale_path = str(output_dir / "rationale.json")
    
    # Override verbose if provided
    if args.verbose:
        config.system.verbose = True
    
    # Initialize LLM client
    try:
        llm_client = create_llm_client(config)
    except Exception as e:
        print(f"Error initializing LLM client: {e}", file=sys.stderr)
        print("Please ensure API keys are set in environment variables:", file=sys.stderr)
        if config.llm.provider == "openai":
            print("  export OPENAI_API_KEY='your-key'", file=sys.stderr)
        elif config.llm.provider == "anthropic":
            print("  export ANTHROPIC_API_KEY='your-key'", file=sys.stderr)
        sys.exit(1)
    
    # Run pipeline
    try:
        result = run_pipeline(
            novel_path=novel_path,
            backstory_path=backstory_path,
            character_name=args.character,
            config=config,
            llm_client=llm_client,
        )
        
        # Print summary
        if config.system.verbose:
            output_layer = OutputLayer(config)
            output_layer.print_summary(result)
        
        print(f"\nResults written to:")
        print(f"  CSV: {config.output.csv_path}")
        print(f"  JSON: {config.output.rationale_path}")
        
        # Exit with appropriate code
        sys.exit(0 if result.label == 1 else 1)
        
    except KeyboardInterrupt:
        print("\nInterrupted by user.", file=sys.stderr)
        sys.exit(130)
    except Exception as e:
        print(f"Error during processing: {e}", file=sys.stderr)
        import traceback
        if config.system.verbose:
            traceback.print_exc()
        sys.exit(1)


def run_pipeline(
    novel_path: Path,
    backstory_path: Path,
    character_name: Optional[str],
    config: Config,
    llm_client: LLMClient,
):
    """
    Run the complete pipeline.
    
    Args:
        novel_path: Path to novel text file
        backstory_path: Path to backstory text file
        character_name: Optional character name
        config: System configuration
        llm_client: LLM client
        
    Returns:
        FinalResult from aggregation
    """
    if config.system.verbose:
        print("Starting pipeline...")
        print(f"Novel: {novel_path}")
        print(f"Backstory: {backstory_path}")
        if character_name:
            print(f"Character: {character_name}")
        print()
    
    # Layer 1: Ingestion
    if config.system.verbose:
        print("Layer 1: Ingesting novel...")
    ingestion_layer = IngestionLayer(config, llm_client)
    chunks = ingestion_layer.ingest_novel(novel_path)
    if config.system.verbose:
        print(f"  Ingested {len(chunks)} chunks")
    
    # Layer 2: Novel Understanding
    if config.system.verbose:
        print("Layer 2: Understanding novel...")
    novel_understanding_layer = NovelUnderstandingLayer(config, llm_client)
    novel_understanding = novel_understanding_layer.understand_novel(chunks)
    if config.system.verbose:
        print(f"  Extracted {len(novel_understanding.events)} events")
        print(f"  Extracted {len(novel_understanding.state_changes)} state changes")
        print(f"  Extracted {len(novel_understanding.commitments)} commitments")
        print(f"  Built timeline with {len(novel_understanding.timeline)} entries")
        print(f"  Built constraint graph with {len(novel_understanding.constraint_graph.nodes)} nodes")
    
    # Layer 3: Backstory Parsing
    if config.system.verbose:
        print("Layer 3: Parsing backstory...")
    backstory_text = backstory_path.read_text(encoding='utf-8')
    backstory_parsing_layer = BackstoryParsingLayer(config, llm_client)
    backstory_analysis = backstory_parsing_layer.parse_backstory(backstory_text, character_name)
    if config.system.verbose:
        print(f"  Extracted {len(backstory_analysis.atomic_claims)} atomic claims")
        print(f"  Extracted {len(backstory_analysis.implied_constraints)} constraints")
        print(f"  Extracted {len(backstory_analysis.expected_behaviors)} expected behaviors")
        if backstory_analysis.main_character:
            print(f"  Main character: {backstory_analysis.main_character}")
    
    # Layer 4: Evidence Retrieval
    if config.system.verbose:
        print("Layer 4: Retrieving evidence...")
    evidence_retrieval_layer = EvidenceRetrievalLayer(
        config,
        ingestion_layer,
        novel_understanding,
    )
    evidence_map = evidence_retrieval_layer.retrieve_evidence_for_claims(
        backstory_analysis.atomic_claims,
        novel_understanding.timeline,
    )
    if config.system.verbose:
        total_evidence = sum(len(segments) for segments in evidence_map.values())
        print(f"  Retrieved {total_evidence} evidence segments across {len(evidence_map)} claims")
    
    # Layer 5: Reasoning Engine
    if config.system.verbose:
        print("Layer 5: Reasoning and validation...")
    reasoning_engine = ReasoningEngine(config, llm_client)
    claim_results = []
    for claim in backstory_analysis.atomic_claims:
        evidence_segments = evidence_map.get(claim.id, [])
        result = reasoning_engine.validate_claim(
            claim,
            evidence_segments,
            novel_understanding,
        )
        claim_results.append(result)
    if config.system.verbose:
        compatible_count = sum(1 for r in claim_results if r.is_compatible)
        contradictory_count = len(claim_results) - compatible_count
        print(f"  Validated {len(claim_results)} claims")
        print(f"  Compatible: {compatible_count}, Contradictory: {contradictory_count}")
    
    # Layer 6: Aggregation
    if config.system.verbose:
        print("Layer 6: Aggregating results...")
    aggregation_layer = AggregationLayer(config)
    final_result = aggregation_layer.aggregate_results(claim_results)
    if config.system.verbose:
        print(f"  Final label: {final_result.label}")
        print(f"  Confidence: {final_result.confidence:.2%}")
    
    # Layer 7: Output
    if config.system.verbose:
        print("Layer 7: Writing output...")
    output_layer = OutputLayer(config)
    csv_path, json_path = output_layer.write_results(
        final_result,
        novel_path,
        backstory_path,
    )
    if config.system.verbose:
        print(f"  Written CSV: {csv_path}")
        print(f"  Written JSON: {json_path}")
    
    return final_result


if __name__ == "__main__":
    main()

