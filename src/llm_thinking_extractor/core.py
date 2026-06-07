"""Extract or strip <thinking> blocks from LLM chain-of-thought output.

Many LLM providers emit internal reasoning inside XML-style ``<thinking>``
tags before the final answer.  This module finds, extracts, and optionally
strips those blocks.

Supported tag variants by default: ``thinking``, ``thought``, ``reasoning``,
``scratchpad``, ``chain_of_thought``.  You can pass any custom tag name.

Example::

    from llm_thinking_extractor import LLMThinkingExtractor

    text = "<thinking>Let me reason...</thinking>The answer is 42."

    ex = LLMThinkingExtractor()
    blocks = ex.extract(text)   # [ThinkingBlock(tag='thinking', content='...', ...)]
    clean  = ex.strip(text)     # "The answer is 42."

    # Custom tag
    ex2 = LLMThinkingExtractor(tags=["scratchpad"])
    ex2.extract("<scratchpad>work</scratchpad>Result")
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any

# Default tag names to search for
_DEFAULT_TAGS = [
    "thinking",
    "thought",
    "reasoning",
    "scratchpad",
    "chain_of_thought",
    "antml:thinking",
]


@dataclass(frozen=True)
class ThinkingBlock:
    """A single extracted thinking block.

    Attributes:
        tag:     The tag name without angle brackets (e.g. ``"thinking"``).
        content: The raw text inside the tags (not stripped).
        index:   Zero-based position among all blocks in the same extraction.
        start:   Character offset of the opening tag in the original text.
        end:     Character offset just past the closing tag.
    """

    tag: str
    content: str
    index: int
    start: int
    end: int


def _build_pattern(tag: str) -> re.Pattern[str]:
    """Build a compiled regex for ``<tag>...</tag>`` (case-insensitive, DOTALL)."""
    escaped = re.escape(tag)
    return re.compile(
        rf"<{escaped}(?:\s[^>]*)?>(.+?)</{escaped}>",
        re.DOTALL | re.IGNORECASE,
    )


class LLMThinkingExtractor:
    """Extract or strip ``<thinking>`` blocks from LLM output.

    Args:
        tags: List of tag names to scan for.  Defaults to
              ``["thinking", "thought", "reasoning", "scratchpad",
              "chain_of_thought", "antml:thinking"]``.
        strip_whitespace: When ``True``, :attr:`ThinkingBlock.content` has
                          leading/trailing whitespace stripped.  Default
                          ``True``.
    """

    def __init__(
        self,
        tags: list[str] | None = None,
        *,
        strip_whitespace: bool = True,
    ) -> None:
        self._tags = list(tags) if tags is not None else list(_DEFAULT_TAGS)
        self._strip = strip_whitespace
        self._patterns: dict[str, re.Pattern[str]] = {
            tag: _build_pattern(tag) for tag in self._tags
        }

    # ------------------------------------------------------------------
    # Core operations
    # ------------------------------------------------------------------

    def extract(self, text: str) -> list[ThinkingBlock]:
        """Return all thinking blocks found in *text*, in document order.

        Blocks from all configured tags are returned together, sorted by
        their start offset.  When tag variants are nested (for example a
        ``<thought>`` block inside a ``<thinking>`` block) only the
        outermost block is reported, so nested content is never
        double-counted.

        Args:
            text: LLM output string.

        Returns:
            List of :class:`ThinkingBlock` objects.
        """
        found: list[tuple[int, int, str, str]] = []  # (start, end, tag, raw_content)
        for tag, pattern in self._patterns.items():
            for m in pattern.finditer(text):
                raw = m.group(1)
                found.append((m.start(), m.end(), tag, raw))
        # Order by start offset, then by widest span first so a containing
        # block is seen before any block nested inside it.
        found.sort(key=lambda x: (x[0], -x[1]))

        blocks: list[ThinkingBlock] = []
        max_end = -1  # end offset of the last accepted (outermost) block
        index = 0
        for start, end, tag, raw in found:
            # Skip blocks fully contained within an already-accepted block.
            if start < max_end:
                continue
            content = raw.strip() if self._strip else raw
            blocks.append(
                ThinkingBlock(
                    tag=tag, content=content, index=index, start=start, end=end
                )
            )
            index += 1
            max_end = end
        return blocks

    def extract_first(self, text: str) -> ThinkingBlock | None:
        """Return the first thinking block, or ``None`` if none found."""
        blocks = self.extract(text)
        return blocks[0] if blocks else None

    def extract_content(self, text: str) -> list[str]:
        """Return just the content strings from all thinking blocks."""
        return [b.content for b in self.extract(text)]

    def extract_first_content(self, text: str) -> str | None:
        """Return the content of the first block, or ``None``."""
        b = self.extract_first(text)
        return b.content if b is not None else None

    def strip(self, text: str, *, keep_newlines: bool = False) -> str:
        """Remove all thinking blocks from *text*.

        Args:
            text:           LLM output string.
            keep_newlines:  When ``True``, replace each removed block with
                            ``"\\n"`` instead of ``""``, preserving paragraph
                            spacing.

        Returns:
            Text with all thinking blocks removed, leading/trailing
            whitespace stripped.
        """
        result = text
        # Process each tag; use a stable re.sub approach
        for pattern in self._patterns.values():
            replacement = "\n" if keep_newlines else ""
            result = pattern.sub(replacement, result)
        return result.strip()

    def split(self, text: str) -> dict[str, Any]:
        """Split *text* into thinking content and the final answer.

        Returns:
            Dict with keys:

            - ``"thinking"`` — list of content strings from all blocks.
            - ``"answer"``   — remaining text after all blocks are stripped,
              leading/trailing whitespace stripped.
        """
        thinking = self.extract_content(text)
        answer = self.strip(text)
        return {"thinking": thinking, "answer": answer}

    def has_thinking(self, text: str) -> bool:
        """Return ``True`` if *text* contains at least one thinking block."""
        return self.extract_first(text) is not None

    def count(self, text: str) -> int:
        """Return the number of thinking blocks in *text*."""
        return len(self.extract(text))

    def tags(self) -> list[str]:
        """Return the list of configured tag names."""
        return list(self._tags)

    def __repr__(self) -> str:
        return f"LLMThinkingExtractor(tags={self._tags!r})"
