"""LLM package for local inference."""

from .llm_interface import LLMInterface
from .prompt_templates import PromptTemplates

__all__ = ['LLMInterface', 'PromptTemplates']
