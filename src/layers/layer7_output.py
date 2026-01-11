"""
Layer 7: Output
Write results to CSV and JSON rationale files.
"""

from pathlib import Path
from typing import List, Optional
import csv
import json
from datetime import datetime

from src.models import FinalResult, ClaimValidationResult
from src.utils.config_loader import Config


class OutputLayer:
    """Layer 7: Output formatting and file writing."""
    
    def __init__(self, config: Config):
        """
        Initialize output layer.
        
        Args:
            config: System configuration
        """
        self.config = config
    
    def write_results(
        self,
        final_result: FinalResult,
        novel_path: Optional[Path] = None,
        backstory_path: Optional[Path] = None,
    ) -> tuple[Path, Path]:
        """
        Write results to CSV and JSON files.
        
        Args:
            final_result: Final result from aggregation
            novel_path: Optional path to input novel
            backstory_path: Optional path to input backstory
            
        Returns:
            Tuple of (csv_path, json_path)
        """
        # Ensure output directory exists
        csv_path = Path(self.config.output.csv_path)
        json_path = Path(self.config.output.rationale_path)
        
        csv_path.parent.mkdir(parents=True, exist_ok=True)
        json_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Write CSV
        self._write_csv(csv_path, final_result, novel_path, backstory_path)
        
        # Write JSON rationale
        self._write_json(json_path, final_result, novel_path, backstory_path)
        
        return csv_path, json_path
    
    def _write_csv(
        self,
        csv_path: Path,
        final_result: FinalResult,
        novel_path: Optional[Path] = None,
        backstory_path: Optional[Path] = None,
    ):
        """Write results to CSV file."""
        with open(csv_path, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            
            # Header
            header = [
                "timestamp",
                "novel_path",
                "backstory_path",
                "label",
                "confidence",
                "total_claims",
                "compatible_claims",
                "contradictory_claims",
                "has_hard_contradiction",
                "weighted_score",
            ]
            
            if self.config.output.include_confidence_scores:
                header.append("rationale_summary")
            
            writer.writerow(header)
            
            # Data row
            row = [
                datetime.now().isoformat(),
                str(novel_path) if novel_path else "",
                str(backstory_path) if backstory_path else "",
                final_result.label,
                f"{final_result.confidence:.4f}",
                final_result.total_claims,
                final_result.compatible_claims,
                final_result.contradictory_claims,
                1 if final_result.has_hard_contradiction else 0,
                f"{final_result.weighted_score:.4f}" if final_result.weighted_score is not None else "",
            ]
            
            if self.config.output.include_confidence_scores:
                row.append(final_result.overall_rationale[:200])  # Truncate
            
            writer.writerow(row)
            
            # Optional: Write per-claim results if enabled
            if self.config.output.include_evidence:
                writer.writerow([])  # Empty row
                writer.writerow(["Claim Results:"])
                claim_header = [
                    "claim_id",
                    "is_compatible",
                    "confidence",
                    "num_contradictions",
                    "num_supporting_evidence",
                    "rationale",
                ]
                writer.writerow(claim_header)
                
                for claim_result in final_result.claim_results:
                    claim_row = [
                        claim_result.claim_id[:20],  # Truncate ID
                        1 if claim_result.is_compatible else 0,
                        f"{claim_result.confidence:.4f}",
                        len(claim_result.contradictions),
                        len(claim_result.supporting_evidence),
                        claim_result.rationale[:150],  # Truncate
                    ]
                    writer.writerow(claim_row)
    
    def _write_json(
        self,
        json_path: Path,
        final_result: FinalResult,
        novel_path: Optional[Path] = None,
        backstory_path: Optional[Path] = None,
    ):
        """Write detailed rationale to JSON file."""
        output_data = {
            "metadata": {
                "timestamp": datetime.now().isoformat(),
                "novel_path": str(novel_path) if novel_path else None,
                "backstory_path": str(backstory_path) if backstory_path else None,
                "config": {
                    "aggregation_threshold": self.config.aggregation.final_threshold,
                    "hard_contradiction_threshold": self.config.aggregation.hard_contradiction_threshold,
                    "weighted_scoring": self.config.aggregation.weighted_scoring,
                },
            },
            "final_result": {
                "label": final_result.label,
                "confidence": final_result.confidence,
                "total_claims": final_result.total_claims,
                "compatible_claims": final_result.compatible_claims,
                "contradictory_claims": final_result.contradictory_claims,
                "has_hard_contradiction": final_result.has_hard_contradiction,
                "weighted_score": final_result.weighted_score,
                "overall_rationale": final_result.overall_rationale,
            },
        }
        
        # Include claim-level results if enabled
        if self.config.output.include_evidence:
            claim_results_data = []
            for claim_result in final_result.claim_results:
                claim_data = {
                    "claim_id": claim_result.claim_id,
                    "is_compatible": claim_result.is_compatible,
                    "confidence": claim_result.confidence,
                    "rationale": claim_result.rationale,
                    "num_contradictions": len(claim_result.contradictions),
                    "num_supporting_evidence": len(claim_result.supporting_evidence),
                }
                
                # Include contradictions if present
                if claim_result.contradictions:
                    contradictions_data = []
                    for contr in claim_result.contradictions:
                        contr_data = {
                            "type": contr.contradiction_type.value,
                            "reasoning": contr.reasoning,
                            "confidence": contr.confidence,
                            "evidence_segments": len(contr.evidence_segments),
                        }
                        if self.config.output.include_evidence:
                            contr_data["evidence_texts"] = [
                                seg.text[:200] for seg in contr.evidence_segments[:3]
                            ]
                        contradictions_data.append(contr_data)
                    claim_data["contradictions"] = contradictions_data
                
                # Include supporting evidence if present
                if claim_result.supporting_evidence and self.config.output.include_evidence:
                    claim_data["supporting_evidence"] = [
                        {
                            "text": seg.text[:200],
                            "relevance_score": seg.relevance_score,
                            "chapter": seg.chapter,
                        }
                        for seg in claim_result.supporting_evidence[:5]
                    ]
                
                claim_results_data.append(claim_data)
            
            output_data["claim_results"] = claim_results_data
        
        # Include timeline if enabled
        if self.config.output.include_timeline:
            # Timeline would come from novel_understanding, but we don't have it here
            # This is a placeholder for future enhancement
            pass
        
        with open(json_path, 'w', encoding='utf-8') as f:
            json.dump(output_data, f, indent=2, ensure_ascii=False)
    
    def print_summary(self, final_result: FinalResult):
        """Print summary to console."""
        print("\n" + "=" * 80)
        print("NOVEL-BACKSTORY CONSISTENCY CHECK RESULTS")
        print("=" * 80)
        print(f"Label: {final_result.label} ({'CONSISTENT' if final_result.label == 1 else 'INCONSISTENT'})")
        print(f"Confidence: {final_result.confidence:.2%}")
        print(f"Total Claims: {final_result.total_claims}")
        print(f"  Compatible: {final_result.compatible_claims}")
        print(f"  Contradictory: {final_result.contradictory_claims}")
        if final_result.weighted_score is not None:
            print(f"Weighted Score: {final_result.weighted_score:.2%}")
        print(f"Hard Contradiction: {'Yes' if final_result.has_hard_contradiction else 'No'}")
        print("\nRationale:")
        print(final_result.overall_rationale)
        print("=" * 80 + "\n")

