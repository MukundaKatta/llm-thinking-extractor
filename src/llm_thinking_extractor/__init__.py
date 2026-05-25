"""Extract or strip <thinking> blocks from LLM chain-of-thought output."""

from __future__ import annotations

from llm_thinking_extractor.core import LLMThinkingExtractor, ThinkingBlock

__all__ = ["LLMThinkingExtractor", "ThinkingBlock"]
__version__ = "0.1.0"
