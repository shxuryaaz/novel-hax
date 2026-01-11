"""
Layer 3: Backstory Parsing
Parse backstory into atomic claims, constraints, and expected behaviors.
"""

from typing import List, Optional
import uuid

from src.models import AtomicClaim, BackstoryAnalysis, ClaimType
from src.utils.config_loader import Config
from src.utils.llm_client import LLMClient


class BackstoryParsingLayer:
    """Layer 3: Backstory parsing and claim extraction."""
    
    def __init__(self, config: Config, llm_client: LLMClient):
        """
        Initialize backstory parsing layer.
        
        Args:
            config: System configuration
            llm_client: LLM client for parsing
        """
        self.config = config
        self.llm_client = llm_client
    
    def parse_backstory(self, backstory: str, character_name: Optional[str] = None) -> BackstoryAnalysis:
        """
        Parse backstory into structured claims and constraints.
        
        Args:
            backstory: Raw backstory text
            character_name: Optional name of central character
            
        Returns:
            BackstoryAnalysis with extracted claims and constraints
        """
        # Extract atomic claims
        atomic_claims: List[AtomicClaim] = []
        if self.config.backstory_parsing.extract_atomic_claims:
            atomic_claims = self._extract_atomic_claims(backstory, character_name)
        
        # Extract implied constraints
        implied_constraints: List[str] = []
        if self.config.backstory_parsing.extract_constraints:
            implied_constraints = self._extract_constraints(backstory, atomic_claims)
        
        # Extract expected behaviors
        expected_behaviors: List[str] = []
        if self.config.backstory_parsing.extract_expected_behaviors:
            expected_behaviors = self._extract_expected_behaviors(backstory, atomic_claims)
        
        # Identify main character if not provided
        if character_name is None:
            character_name = self._identify_main_character(backstory, atomic_claims)
        
        return BackstoryAnalysis(
            atomic_claims=atomic_claims,
            implied_constraints=implied_constraints,
            expected_behaviors=expected_behaviors,
            main_character=character_name,
        )
    
    def _extract_atomic_claims(self, backstory: str, character_name: Optional[str] = None) -> List[AtomicClaim]:
        """Extract atomic claims from backstory."""
        system_prompt = """You are an expert at parsing backstory text into atomic, testable claims.

Break down the backstory into individual atomic claims that can be verified against narrative evidence.
Each claim should be:
- Specific and concrete
- Independently verifiable
- Linked to a character if applicable
- Categorized by type: fact, constraint, behavior, relationship, trait, or event

For each claim, also identify:
- Expected future implications (what behaviors/events this should lead to)
- Constraints (what limits or requirements this imposes)

Return a JSON array of atomic claims."""
        
        prompt = f"""Parse the following backstory into atomic claims:

{backstory}

{f'Focus on claims related to the character: {character_name}' if character_name else ''}

Return a JSON array with this structure:
[
  {{
    "claim_type": "fact|constraint|behavior|relationship|trait|event",
    "text": "the atomic claim",
    "character": "character name (if applicable)",
    "expected_implications": ["implication 1", "implication 2"],
    "constraints": ["constraint 1", "constraint 2"]
  }}
]

Be thorough and extract all meaningful claims."""
        
        schema = {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "claim_type": {
                        "type": "string",
                        "enum": ["fact", "constraint", "behavior", "relationship", "trait", "event"],
                    },
                    "text": {"type": "string"},
                    "character": {"type": "string"},
                    "expected_implications": {
                        "type": "array",
                        "items": {"type": "string"},
                    },
                    "constraints": {
                        "type": "array",
                        "items": {"type": "string"},
                    },
                },
                "required": ["claim_type", "text"],
            },
        }
        
        try:
            response = self.llm_client.call_structured(prompt, system_prompt, schema)
            claims_data = response if isinstance(response, list) else response.get("claims", [])
            
            atomic_claims: List[AtomicClaim] = []
            for idx, claim_data in enumerate(claims_data):
                claim_type_str = claim_data.get("claim_type", "fact")
                try:
                    claim_type = ClaimType(claim_type_str)
                except ValueError:
                    claim_type = ClaimType.FACT
                
                claim = AtomicClaim(
                    id=str(uuid.uuid4()),
                    claim_type=claim_type,
                    text=claim_data.get("text", ""),
                    character=claim_data.get("character") or character_name,
                    expected_implications=claim_data.get("expected_implications", []),
                    constraints=claim_data.get("constraints", []),
                    confidence=1.0,
                )
                atomic_claims.append(claim)
            
            return atomic_claims
        except Exception as e:
            print(f"Error extracting atomic claims: {e}")
            return []
    
    def _extract_constraints(self, backstory: str, claims: List[AtomicClaim]) -> List[str]:
        """Extract implied constraints from backstory and claims."""
        # Gather constraints from claims
        constraints: List[str] = []
        
        for claim in claims:
            constraints.extend(claim.constraints)
        
        # Extract additional global constraints from backstory
        system_prompt = """Extract global constraints, rules, and limitations that the backstory imposes on the narrative."""
        
        prompt = f"""From this backstory, extract global constraints and rules that must be maintained:

{backstory}

Return a JSON array of constraint strings."""
        
        schema = {
            "type": "array",
            "items": {"type": "string"},
        }
        
        try:
            response = self.llm_client.call_structured(prompt, system_prompt, schema)
            global_constraints = response if isinstance(response, list) else response.get("constraints", [])
            constraints.extend(global_constraints)
        except Exception as e:
            print(f"Error extracting global constraints: {e}")
        
        # Deduplicate
        return list(set(constraints))
    
    def _extract_expected_behaviors(self, backstory: str, claims: List[AtomicClaim]) -> List[str]:
        """Extract expected behaviors from backstory and claims."""
        behaviors: List[str] = []
        
        # Gather from claim implications
        for claim in claims:
            behaviors.extend(claim.expected_implications)
        
        # Extract additional behaviors from backstory
        system_prompt = """Extract expected behaviors, actions, and patterns that should follow from the backstory."""
        
        prompt = f"""From this backstory, extract expected behaviors and patterns:

{backstory}

Return a JSON array of expected behavior strings."""
        
        schema = {
            "type": "array",
            "items": {"type": "string"},
        }
        
        try:
            response = self.llm_client.call_structured(prompt, system_prompt, schema)
            global_behaviors = response if isinstance(response, list) else response.get("behaviors", [])
            behaviors.extend(global_behaviors)
        except Exception as e:
            print(f"Error extracting expected behaviors: {e}")
        
        return list(set(behaviors))
    
    def _identify_main_character(self, backstory: str, claims: List[AtomicClaim]) -> Optional[str]:
        """Identify the main character from backstory and claims."""
        # Count character mentions in claims
        character_counts: dict[str, int] = {}
        for claim in claims:
            if claim.character:
                character_counts[claim.character] = character_counts.get(claim.character, 0) + 1
        
        if character_counts:
            return max(character_counts.items(), key=lambda x: x[1])[0]
        
        # Fallback: extract from backstory text
        system_prompt = """Identify the main character from the backstory."""
        prompt = f"""Identify the main character in this backstory:

{backstory}

Return JSON with 'character' field."""
        
        schema = {
            "type": "object",
            "properties": {
                "character": {"type": "string"},
            },
        }
        
        try:
            response = self.llm_client.call_structured(prompt, system_prompt, schema)
            return response.get("character") if isinstance(response, dict) else None
        except Exception:
            return None

