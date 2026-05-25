# llm-thinking-extractor

Extract or strip thinking blocks from LLM chain-of-thought output.

Supports tags: thinking, thought, reasoning, scratchpad, chain_of_thought, antml:thinking

## Install

pip install llm-thinking-extractor

## Usage

from llm_thinking_extractor import LLMThinkingExtractor

ex = LLMThinkingExtractor()
text = ex.strip(model_output)   # remove thinking blocks
blocks = ex.extract(model_output)   # ThinkingBlock objects
out = ex.split(model_output)   # {thinking: [...], answer: str}

## License

MIT
