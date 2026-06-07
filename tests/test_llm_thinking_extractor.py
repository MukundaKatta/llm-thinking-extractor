"""Tests for llm_thinking_extractor.

These tests use only the Python standard library (:mod:`unittest`) and can be
run with::

    python3 -m unittest discover -s tests
"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

# Support a ``src/`` layout without requiring an editable install, so the
# suite runs with a bare ``python3 -m unittest discover -s tests``.
_SRC = Path(__file__).resolve().parent.parent / "src"
if _SRC.is_dir() and str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))

from llm_thinking_extractor import LLMThinkingExtractor, ThinkingBlock  # noqa: E402

_SIMPLE = "<thinking>Let me think</thinking>Answer is 42."


class ConstructorTests(unittest.TestCase):
    def test_repr(self) -> None:
        ex = LLMThinkingExtractor()
        self.assertIn("LLMThinkingExtractor", repr(ex))
        self.assertIn("thinking", repr(ex))

    def test_custom_tags(self) -> None:
        ex = LLMThinkingExtractor(tags=["scratch"])
        self.assertEqual(ex.tags(), ["scratch"])

    def test_tags_returns_copy(self) -> None:
        # Mutating the returned list must not affect internal state.
        ex = LLMThinkingExtractor(tags=["a", "b"])
        returned = ex.tags()
        returned.append("c")
        self.assertEqual(ex.tags(), ["a", "b"])

    def test_default_tags_present(self) -> None:
        ex = LLMThinkingExtractor()
        for tag in ("thinking", "thought", "reasoning", "scratchpad"):
            self.assertIn(tag, ex.tags())


class ExtractBasicsTests(unittest.TestCase):
    def setUp(self) -> None:
        self.ex = LLMThinkingExtractor()

    def test_extract_returns_block(self) -> None:
        blocks = self.ex.extract(_SIMPLE)
        self.assertEqual(len(blocks), 1)
        self.assertIsInstance(blocks[0], ThinkingBlock)

    def test_extract_block_tag(self) -> None:
        self.assertEqual(self.ex.extract(_SIMPLE)[0].tag, "thinking")

    def test_extract_block_content(self) -> None:
        self.assertEqual(self.ex.extract(_SIMPLE)[0].content, "Let me think")

    def test_extract_block_index(self) -> None:
        self.assertEqual(self.ex.extract(_SIMPLE)[0].index, 0)

    def test_extract_block_start_end(self) -> None:
        b = self.ex.extract(_SIMPLE)[0]
        self.assertEqual(b.start, 0)
        self.assertEqual(b.end, len("<thinking>Let me think</thinking>"))

    def test_extract_no_block(self) -> None:
        self.assertEqual(self.ex.extract("no tags here"), [])

    def test_extract_multiple_blocks(self) -> None:
        text = "<thinking>A</thinking><thinking>B</thinking>Done"
        blocks = self.ex.extract(text)
        self.assertEqual(len(blocks), 2)
        self.assertEqual(blocks[0].content, "A")
        self.assertEqual(blocks[1].content, "B")
        self.assertEqual(blocks[1].index, 1)

    def test_extract_multiline_content(self) -> None:
        text = "<thinking>\nline1\nline2\n</thinking>answer"
        b = self.ex.extract(text)[0]
        self.assertIn("line1", b.content)
        self.assertIn("line2", b.content)

    def test_block_is_frozen(self) -> None:
        b = self.ex.extract(_SIMPLE)[0]
        with self.assertRaises(Exception):
            b.content = "mutated"  # type: ignore[misc]


class WhitespaceTests(unittest.TestCase):
    def test_strip_whitespace_true(self) -> None:
        ex = LLMThinkingExtractor(strip_whitespace=True)
        b = ex.extract("<thinking>  padded  </thinking>end")[0]
        self.assertEqual(b.content, "padded")

    def test_strip_whitespace_false(self) -> None:
        ex = LLMThinkingExtractor(strip_whitespace=False)
        b = ex.extract("<thinking>  padded  </thinking>end")[0]
        self.assertEqual(b.content, "  padded  ")


class TagVariantTests(unittest.TestCase):
    def setUp(self) -> None:
        self.ex = LLMThinkingExtractor()

    def test_thought_tag(self) -> None:
        self.assertEqual(
            self.ex.extract("<thought>Some thought</thought>Answer")[0].tag, "thought"
        )

    def test_reasoning_tag(self) -> None:
        self.assertEqual(
            self.ex.extract("<reasoning>reasoning</reasoning>Done")[0].tag, "reasoning"
        )

    def test_scratchpad_tag(self) -> None:
        self.assertEqual(
            self.ex.extract("<scratchpad>work</scratchpad>final")[0].tag, "scratchpad"
        )

    def test_chain_of_thought_tag(self) -> None:
        self.assertEqual(
            self.ex.extract("<chain_of_thought>s</chain_of_thought>done")[0].tag,
            "chain_of_thought",
        )

    def test_custom_tag(self) -> None:
        ex = LLMThinkingExtractor(tags=["myblock"])
        self.assertEqual(ex.extract("<myblock>inner</myblock>end")[0].content, "inner")

    def test_with_attributes(self) -> None:
        text = "<thinking type='extended'>thought</thinking>answer"
        blocks = self.ex.extract(text)
        self.assertEqual(len(blocks), 1)
        self.assertEqual(blocks[0].content, "thought")

    def test_case_insensitive(self) -> None:
        blocks = self.ex.extract("<THINKING>upper</THINKING>answer")
        self.assertEqual(len(blocks), 1)
        self.assertEqual(blocks[0].content, "upper")


class ExtractVariantMethodTests(unittest.TestCase):
    def setUp(self) -> None:
        self.ex = LLMThinkingExtractor()

    def test_extract_first_returns_first(self) -> None:
        text = "<thinking>A</thinking><thinking>B</thinking>Done"
        b = self.ex.extract_first(text)
        self.assertIsNotNone(b)
        assert b is not None
        self.assertEqual(b.content, "A")

    def test_extract_first_none(self) -> None:
        self.assertIsNone(self.ex.extract_first("no tags"))

    def test_extract_content(self) -> None:
        text = "<thinking>A</thinking><thought>B</thought>Done"
        self.assertEqual(self.ex.extract_content(text), ["A", "B"])

    def test_extract_first_content(self) -> None:
        self.assertEqual(self.ex.extract_first_content(_SIMPLE), "Let me think")

    def test_extract_first_content_none(self) -> None:
        self.assertIsNone(self.ex.extract_first_content("no tags"))


class StripTests(unittest.TestCase):
    def setUp(self) -> None:
        self.ex = LLMThinkingExtractor()

    def test_strip_removes_block(self) -> None:
        result = self.ex.strip(_SIMPLE)
        self.assertEqual(result, "Answer is 42.")
        self.assertNotIn("thinking", result.lower())

    def test_strip_multiple_blocks(self) -> None:
        text = "<thinking>A</thinking>middle<thinking>B</thinking>end"
        result = self.ex.strip(text)
        self.assertNotIn("A", result)
        self.assertNotIn("B", result)
        self.assertIn("middle", result)
        self.assertIn("end", result)

    def test_strip_keep_newlines(self) -> None:
        text = "<thinking>A</thinking>middle<thinking>B</thinking>end"
        result = self.ex.strip(text, keep_newlines=True)
        self.assertIn("\n", result)
        self.assertNotIn("A", result)
        self.assertNotIn("B", result)

    def test_strip_no_blocks(self) -> None:
        self.assertEqual(self.ex.strip("plain text"), "plain text")

    def test_strip_strips_outer_whitespace(self) -> None:
        self.assertEqual(self.ex.strip("<thinking>T</thinking>  answer  "), "answer")

    def test_strip_different_tags(self) -> None:
        text = "<thought>T1</thought>middle<reasoning>R1</reasoning>end"
        result = self.ex.strip(text)
        self.assertNotIn("T1", result)
        self.assertNotIn("R1", result)
        self.assertIn("middle", result)
        self.assertIn("end", result)


class SplitTests(unittest.TestCase):
    def setUp(self) -> None:
        self.ex = LLMThinkingExtractor()

    def test_split_basic(self) -> None:
        out = self.ex.split(_SIMPLE)
        self.assertEqual(out["thinking"], ["Let me think"])
        self.assertEqual(out["answer"], "Answer is 42.")

    def test_split_no_thinking(self) -> None:
        out = self.ex.split("plain answer")
        self.assertEqual(out["thinking"], [])
        self.assertEqual(out["answer"], "plain answer")

    def test_split_multiple(self) -> None:
        text = "<thinking>T1</thinking><thought>T2</thought>Answer"
        out = self.ex.split(text)
        self.assertEqual(len(out["thinking"]), 2)
        self.assertEqual(out["answer"], "Answer")


class PredicateTests(unittest.TestCase):
    def test_has_thinking_true(self) -> None:
        self.assertTrue(LLMThinkingExtractor().has_thinking(_SIMPLE))

    def test_has_thinking_false(self) -> None:
        self.assertFalse(LLMThinkingExtractor().has_thinking("no tags"))

    def test_count_zero(self) -> None:
        self.assertEqual(LLMThinkingExtractor().count("no tags"), 0)

    def test_count_one(self) -> None:
        self.assertEqual(LLMThinkingExtractor().count(_SIMPLE), 1)

    def test_count_two(self) -> None:
        text = "<thinking>A</thinking><thinking>B</thinking>done"
        self.assertEqual(LLMThinkingExtractor().count(text), 2)


class OrderingTests(unittest.TestCase):
    def test_extract_sorted_by_start(self) -> None:
        text = "<thought>first</thought><thinking>second</thinking>end"
        blocks = LLMThinkingExtractor().extract(text)
        self.assertLess(blocks[0].start, blocks[1].start)
        self.assertEqual(blocks[0].content, "first")
        self.assertEqual(blocks[1].content, "second")


class EdgeCaseTests(unittest.TestCase):
    def setUp(self) -> None:
        self.ex = LLMThinkingExtractor()

    def test_empty_thinking_not_matched(self) -> None:
        # The regex requires at least one character inside (.+?).
        self.assertEqual(len(self.ex.extract("<thinking></thinking>answer")), 0)

    def test_only_thinking_no_answer(self) -> None:
        out = self.ex.split("<thinking>only reasoning</thinking>")
        self.assertEqual(out["thinking"], ["only reasoning"])
        self.assertEqual(out["answer"], "")

    def test_empty_string(self) -> None:
        self.assertEqual(self.ex.extract(""), [])
        self.assertEqual(self.ex.strip(""), "")
        self.assertEqual(self.ex.split(""), {"thinking": [], "answer": ""})


class NestedBlockTests(unittest.TestCase):
    """Regression tests for nested tag variants.

    Previously a block nested inside another (for example ``<thought>``
    inside ``<thinking>``) was reported twice -- once as part of the outer
    block's content and once as a standalone block -- which made
    :meth:`count` and :meth:`split` double-count nested reasoning.
    """

    def setUp(self) -> None:
        self.ex = LLMThinkingExtractor()
        self.nested = "<thinking>outer <thought>inner</thought> more</thinking>tail"

    def test_nested_reports_single_outer_block(self) -> None:
        blocks = self.ex.extract(self.nested)
        self.assertEqual(len(blocks), 1)
        self.assertEqual(blocks[0].tag, "thinking")
        self.assertIn("inner", blocks[0].content)

    def test_nested_count_is_one(self) -> None:
        self.assertEqual(self.ex.count(self.nested), 1)

    def test_nested_split_no_duplicate(self) -> None:
        out = self.ex.split(self.nested)
        self.assertEqual(len(out["thinking"]), 1)
        self.assertEqual(out["answer"], "tail")

    def test_nested_strip_removes_everything(self) -> None:
        self.assertEqual(self.ex.strip(self.nested), "tail")

    def test_indices_are_contiguous_after_dedup(self) -> None:
        text = "<thinking>a <thought>b</thought></thinking>x<thinking>c</thinking>"
        blocks = self.ex.extract(text)
        self.assertEqual([b.index for b in blocks], list(range(len(blocks))))
        self.assertEqual(len(blocks), 2)


if __name__ == "__main__":
    unittest.main()
