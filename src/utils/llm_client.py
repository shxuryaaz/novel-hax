"""
LLM client for interacting with OpenAI, Anthropic, or local models.
Provides unified interface for all LLM operations.
"""

from typing import Optional, Dict, Any, List
import json
import os
from abc import ABC, abstractmethod

from src.utils.config_loader import Config, LLMConfig


class LLMClient(ABC):
    """Abstract base class for LLM clients."""
    
    @abstractmethod
    def call(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        response_format: Optional[Dict[str, Any]] = None,
    ) -> str:
        """Call the LLM with given prompt."""
        pass
    
    @abstractmethod
    def call_structured(
        self,
        prompt: str,
        system_prompt: str,
        schema: Dict[str, Any],
        temperature: Optional[float] = None,
    ) -> Dict[str, Any]:
        """Call the LLM and return structured JSON response."""
        pass


class OpenAIClient(LLMClient):
    """OpenAI API client."""
    
    def __init__(self, config: LLMConfig):
        """Initialize OpenAI client."""
        try:
            from openai import OpenAI
        except ImportError:
            raise ImportError("openai package not installed. Install with: pip install openai")
        
        if not config.api_key:
            raise ValueError("OpenAI API key not provided. Set OPENAI_API_KEY environment variable.")
        
        self.client = OpenAI(api_key=config.api_key)
        self.config = config
        self.model = config.model
        self.default_temperature = config.temperature
        self.default_max_tokens = config.max_tokens
    
    def call(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        response_format: Optional[Dict[str, Any]] = None,
    ) -> str:
        """Call OpenAI API."""
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})
        
        params = {
            "model": self.model,
            "messages": messages,
            "temperature": temperature if temperature is not None else self.default_temperature,
            "max_tokens": max_tokens if max_tokens is not None else self.default_max_tokens,
        }
        
        if response_format:
            params["response_format"] = response_format
        
        response = self.client.chat.completions.create(**params)
        return response.choices[0].message.content
    
    def call_structured(
        self,
        prompt: str,
        system_prompt: str,
        schema: Dict[str, Any],
        temperature: Optional[float] = None,
    ) -> Dict[str, Any]:
        """Call OpenAI API with JSON schema response format."""
        response_format = {"type": "json_schema", "json_schema": {"schema": schema, "strict": True}}
        response_text = self.call(
            prompt=prompt,
            system_prompt=system_prompt,
            temperature=temperature if temperature is not None else self.default_temperature,
            response_format=response_format,
        )
        return json.loads(response_text)


class AnthropicClient(LLMClient):
    """Anthropic API client."""
    
    def __init__(self, config: LLMConfig):
        """Initialize Anthropic client."""
        try:
            from anthropic import Anthropic
        except ImportError:
            raise ImportError("anthropic package not installed. Install with: pip install anthropic")
        
        if not config.api_key:
            raise ValueError("Anthropic API key not provided. Set ANTHROPIC_API_KEY environment variable.")
        
        self.client = Anthropic(api_key=config.api_key)
        self.config = config
        self.model = config.model
        self.default_temperature = config.temperature
        self.default_max_tokens = config.max_tokens
    
    def call(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        response_format: Optional[Dict[str, Any]] = None,
    ) -> str:
        """Call Anthropic API."""
        system_message = system_prompt if system_prompt else ""
        
        params = {
            "model": self.model,
            "max_tokens": max_tokens if max_tokens is not None else self.default_max_tokens,
            "temperature": temperature if temperature is not None else self.default_temperature,
            "system": system_message,
            "messages": [{"role": "user", "content": prompt}],
        }
        
        response = self.client.messages.create(**params)
        return response.content[0].text
    
    def call_structured(
        self,
        prompt: str,
        system_prompt: str,
        schema: Dict[str, Any],
        temperature: Optional[float] = None,
    ) -> Dict[str, Any]:
        """Call Anthropic API and parse JSON response."""
        # Anthropic doesn't support strict JSON schema, so we request JSON and parse
        enhanced_prompt = f"{prompt}\n\nRespond with valid JSON matching this schema: {json.dumps(schema, indent=2)}"
        
        response_text = self.call(
            prompt=enhanced_prompt,
            system_prompt=system_prompt,
            temperature=temperature if temperature is not None else self.default_temperature,
        )
        
        # Extract JSON from response (might be wrapped in markdown)
        response_text = response_text.strip()
        if response_text.startswith("```json"):
            response_text = response_text[7:]
        if response_text.startswith("```"):
            response_text = response_text[3:]
        if response_text.endswith("```"):
            response_text = response_text[:-3]
        response_text = response_text.strip()
        
        return json.loads(response_text)


def create_llm_client(config: Config) -> LLMClient:
    """
    Factory function to create appropriate LLM client based on configuration.
    
    Args:
        config: System configuration
        
    Returns:
        LLMClient instance
    """
    if config.llm.provider == "openai":
        return OpenAIClient(config.llm)
    elif config.llm.provider == "anthropic":
        return AnthropicClient(config.llm)
    else:
        raise ValueError(f"Unsupported LLM provider: {config.llm.provider}")

