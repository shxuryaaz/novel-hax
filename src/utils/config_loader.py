"""
Configuration loader for the novel-backstory consistency checker.
Supports YAML configuration with environment variable overrides.
"""

from pathlib import Path
from typing import Any, Dict, Optional
import yaml
import os
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field


class LLMConfig(BaseSettings):
    """LLM provider configuration."""
    model_config = SettingsConfigDict(env_prefix="LLM_", case_sensitive=False)
    
    provider: str = "openai"
    model: str = "gpt-4o"
    api_key: Optional[str] = Field(default=None)
    temperature: float = 0.0
    max_tokens: int = 4096
    timeout: int = 120


class PathwayConfig(BaseSettings):
    """Pathway configuration."""
    vector_dim: int = 1536
    chunk_size: int = 1000
    chunk_overlap: int = 200
    enable_vector_store: bool = True
    enable_document_store: bool = True


class IngestionConfig(BaseSettings):
    """Ingestion configuration."""
    detect_chapters: bool = True
    chapter_patterns: list[str] = Field(
        default_factory=lambda: [
            r"chapter\s+\d+",
            r"chapter\s+[ivx]+",
            r"^\d+\.\s+"
        ]
    )
    min_chunk_size: int = 200
    max_chunk_size: int = 2000


class NovelUnderstandingConfig(BaseSettings):
    """Novel understanding configuration."""
    extract_events: bool = True
    extract_state_changes: bool = True
    extract_commitments: bool = True
    build_timeline: bool = True
    build_constraint_graph: bool = True
    event_extraction_model: str = "gpt-4o"


class BackstoryParsingConfig(BaseSettings):
    """Backstory parsing configuration."""
    extract_atomic_claims: bool = True
    extract_constraints: bool = True
    extract_expected_behaviors: bool = True
    claim_validation: bool = True


class RetrievalConfig(BaseSettings):
    """Evidence retrieval configuration."""
    top_k: int = 10
    similarity_threshold: float = 0.7
    timeline_grouping: bool = True
    max_segments_per_claim: int = 20


class ReasoningConfig(BaseSettings):
    """Reasoning engine configuration."""
    check_direct_contradiction: bool = True
    check_causal_impossibility: bool = True
    check_behavioral_mismatch: bool = True
    use_rule_checks: bool = True
    use_llm_reasoning: bool = True
    reasoning_model: str = "gpt-4o"
    max_evidence_per_claim: int = 10


class AggregationConfig(BaseSettings):
    """Aggregation configuration."""
    hard_contradiction_threshold: float = 1.0
    weighted_scoring: bool = True
    claim_weights: Dict[str, float] = Field(
        default_factory=lambda: {
            "direct_contradiction": 1.0,
            "causal_impossibility": 0.9,
            "behavioral_mismatch": 0.7
        }
    )
    final_threshold: float = 0.5


class OutputConfig(BaseSettings):
    """Output configuration."""
    csv_path: str = "data/output/results.csv"
    rationale_path: str = "data/output/rationale.json"
    include_evidence: bool = True
    include_timeline: bool = True
    include_confidence_scores: bool = True


class SystemConfig(BaseSettings):
    """System configuration."""
    deterministic: bool = True
    seed: int = 42
    verbose: bool = True
    log_level: str = "INFO"


class Config:
    """Main configuration class aggregating all sub-configs."""
    
    def __init__(self, config_path: Optional[Path] = None):
        """
        Initialize configuration from YAML file or defaults.
        
        Args:
            config_path: Path to YAML configuration file. If None, uses default.
        """
        if config_path is None:
            config_path = Path(__file__).parent.parent.parent / "config" / "config.yaml"
        
        # Load YAML config
        yaml_config = self._load_yaml(config_path)
        
        # Override with environment variables and build Pydantic models
        self.llm = LLMConfig(**yaml_config.get("llm", {}))
        self.pathway = PathwayConfig(**yaml_config.get("pathway", {}))
        self.ingestion = IngestionConfig(**yaml_config.get("ingestion", {}))
        self.novel_understanding = NovelUnderstandingConfig(**yaml_config.get("novel_understanding", {}))
        self.backstory_parsing = BackstoryParsingConfig(**yaml_config.get("backstory_parsing", {}))
        self.retrieval = RetrievalConfig(**yaml_config.get("retrieval", {}))
        self.reasoning = ReasoningConfig(**yaml_config.get("reasoning", {}))
        self.aggregation = AggregationConfig(**yaml_config.get("aggregation", {}))
        self.output = OutputConfig(**yaml_config.get("output", {}))
        self.system = SystemConfig(**yaml_config.get("system", {}))
        
        # Handle API key from environment (check both prefixed and direct env vars)
        if self.llm.api_key is None:
            if self.llm.provider == "openai":
                self.llm.api_key = os.getenv("OPENAI_API_KEY") or os.getenv("LLM_API_KEY")
            elif self.llm.provider == "anthropic":
                self.llm.api_key = os.getenv("ANTHROPIC_API_KEY") or os.getenv("LLM_API_KEY")
        
        # If still None, try to get from model (pydantic-settings may have loaded it)
        if self.llm.api_key is None:
            try:
                # Re-initialize with environment variables
                env_dict = {k: v for k, v in os.environ.items() if k.startswith("LLM_")}
                if env_dict and "LLM_API_KEY" in env_dict:
                    self.llm.api_key = env_dict["LLM_API_KEY"]
            except Exception:
                pass
        
        # Set random seed for deterministic behavior
        if self.system.deterministic:
            import random
            import numpy as np
            random.seed(self.system.seed)
            np.random.seed(self.system.seed)
    
    @staticmethod
    def _load_yaml(config_path: Path) -> Dict[str, Any]:
        """Load YAML configuration file."""
        if not config_path.exists():
            return {}
        
        with open(config_path, 'r', encoding='utf-8') as f:
            return yaml.safe_load(f) or {}
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert configuration to dictionary."""
        return {
            "llm": self.llm.model_dump(),
            "pathway": self.pathway.model_dump(),
            "ingestion": self.ingestion.model_dump(),
            "novel_understanding": self.novel_understanding.model_dump(),
            "backstory_parsing": self.backstory_parsing.model_dump(),
            "retrieval": self.retrieval.model_dump(),
            "reasoning": self.reasoning.model_dump(),
            "aggregation": self.aggregation.model_dump(),
            "output": self.output.model_dump(),
            "system": self.system.model_dump(),
        }

