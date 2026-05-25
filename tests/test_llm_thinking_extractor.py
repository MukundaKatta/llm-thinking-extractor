"""Tests for llm_thinking_extractor."""

from __future__ import annotations

from llm_thinking_extractor import LLMThinkingExtractor, ThinkingBlock

# ---------------------------------------------------------------------------
# Constructor / repr
# ---------------------------------------------------------------------------


def test_repr():
    ex = LLMThinkingExtractor()
    assert "LLMThinkingExtractor" in repr(ex)
    assert "thinking" in repr(ex)


def test_custom_tags():
    ex = LLMThinkingExtractor(tags=["scratch"])
    assert ex.tags() == ["scratch"]


# ---------------------------------------------------------------------------
# extract basics
# ---------------------------------------------------------------------------

_SIMPLE = "<thinking>Let me think</thinking>Answer is 42."


def test_extract_returns_block():
    ex = LLMThinkingExtractor()
    blocks = ex.extract(_SIMPLE)
    assert len(blocks) == 1
    assert isinstance(blocks[0], ThinkingBlock)


def test_extract_block_tag():
    ex = LLMThinkingExtractor()
    assert ex.extract(_SIMPLE)[0].tag == "thinking"


def test_extract_block_content():
    ex = LLMThinkingExtractor()
    assert ex.extract(_SIMPLE)[0].content == "Let me think"


def test_extract_block_index():
    ex = LLMThinkingExtractor()
    assert ex.extract(_SIMPLE)[0].index == 0


def test_extract_block_start_end():
    ex = LLMThinkingExtractor()
    b = ex.extract(_SIMPLE)[0]
    assert b.start == 0
    assert b.end == len("<thinking>Let me think</thinking>")


def test_extract_no_block():
    ex = LLMThinkingExtractor()
    assert ex.extract("no tags here") == []


def test_extract_multiple_blocks():
    text = "<thinking>A</thinking><thinking>B</thinking>Done"
    ex = LLMThinkingExtractor()
    blocks = ex.extract(text)
    assert len(blocks) == 2
    assert blocks[0].content == "A"
    assert blocks[1].content == "B"
    assert blocks[1].index == 1


def test_extract_multiline_content():
    text = "<thinking>\nline1\nline2\n</thinking>answer"
    ex = LLMThinkingExtractor()
    b = ex.extract(text)[0]
    assert "line1" in b.content
    assert "line2" in b.content


def test_extract_strip_whitespace_true():
    ex = LLMThinkingExtractor(strip_whitespace=True)
    text = "<thinking>  padded  </thinking>end"
    b = ex.extract(text)[0]
    assert b.content == "padded"


def test_extract_strip_whitespace_false():
    ex = LLMThinkingExtractor(strip_whitespace=False)
    text = "<thinking>  padded  </thinking>end"
    b = ex.extract(text)[0]
    assert b.content == "  padded  "


# ---------------------------------------------------------------------------
# extract variants
# ---------------------------------------------------------------------------


def test_extract_thought_tag():
    ex = LLMThinkingExtractor()
    text = "<thought>Some thought</thought>Answer"
    assert ex.extract(text)[0].tag == "thought"


def test_extract_reasoning_tag():
    ex = LLMThinkingExtractor()
    text = "<reasoning>reasoning here</reasoning>Done"
    assert ex.extract(text)[0].tag == "reasoning"


def test_extract_scratchpad_tag():
    ex = LLMThinkingExtractor()
    text = "<scratchpad>work</scratchpad>final"
    assert ex.extract(text)[0].tag == "scratchpad"


def test_extract_chain_of_thought_tag():
    ex = LLMThinkingExtractor()
    text = "<chain_of_thought>steps</chain_of_thought>done"
    assert ex.extract(text)[0].tag == "chain_of_thought"


def test_extract_custom_tag():
    ex = LLMThinkingExtractor(tags=["myblock"])
    text = "<myblock>inner</myblock>end"
    assert ex.extract(text)[0].content == "inner"


def test_extract_with_attributes():
    ex = LLMThinkingExtractor()
    text = "<thinking type='extended'>thought</thinking>answer"
    blocks = ex.extract(text)
    assert len(blocks) == 1
    assert blocks[0].content == "thought"


# ---------------------------------------------------------------------------
# extract_first / extract_content / extract_first_content
# ---------------------------------------------------------------------------


def test_extract_first_returns_first():
    text = "<thinking>A</thinking><thinking>B</thinking>Done"
    ex = LLMThinkingExtractor()
    b = ex.extract_first(text)
    assert b is not None
    assert b.content == "A"


def test_extract_first_none():
    assert LLMThinkingExtractor().extract_first("no tags") is None


def test_extract_content():
    text = "<thinking>A</thinking><thought>B</thought>Done"
    ex = LLMThinkingExtractor()
    assert ex.extract_content(text) == ["A", "B"]


def test_extract_first_content():
    ex = LLMThinkingExtractor()
    assert ex.extract_first_content(_SIMPLE) == "Let me think"


def test_extract_first_content_none():
    assert LLMThinkingExtractor().extract_first_content("no tags") is None


# ---------------------------------------------------------------------------
# strip
# ---------------------------------------------------------------------------


def test_strip_removes_block():
    ex = LLMThinkingExtractor()
    result = ex.strip(_SIMPLE)
    assert result == "Answer is 42."
    assert "thinking" not in result.lower()


def test_strip_multiple_blocks():
    text = "<thinking>A</thinking>middle<thinking>B</thinking>end"
    ex = LLMThinkingExtractor()
    result = ex.strip(text)
    assert "A" not in result
    assert "B" not in result
    assert "middle" in result
    assert "end" in result


def test_strip_keep_newlines():
    ex = LLMThinkingExtractor()
    # Two blocks with text between: newline separator stays after stripping edges
    text = "<thinking>A</thinking>middle<thinking>B</thinking>end"
    result = ex.strip(text, keep_newlines=True)
    assert "\n" in result  # newline between blocks preserved
    assert "A" not in result
    assert "B" not in result


def test_strip_no_blocks():
    ex = LLMThinkingExtractor()
    assert ex.strip("plain text") == "plain text"


def test_strip_strips_outer_whitespace():
    ex = LLMThinkingExtractor()
    text = "<thinking>T</thinking>  answer  "
    assert ex.strip(text) == "answer"


def test_strip_different_tags():
    ex = LLMThinkingExtractor()
    text = "<thought>T1</thought>middle<reasoning>R1</reasoning>end"
    result = ex.strip(text)
    assert "T1" not in result
    assert "R1" not in result
    assert "middle" in result
    assert "end" in result


# ---------------------------------------------------------------------------
# split
# ---------------------------------------------------------------------------


def test_split_basic():
    ex = LLMThinkingExtractor()
    out = ex.split(_SIMPLE)
    assert out["thinking"] == ["Let me think"]
    assert out["answer"] == "Answer is 42."


def test_split_no_thinking():
    ex = LLMThinkingExtractor()
    out = ex.split("plain answer")
    assert out["thinking"] == []
    assert out["answer"] == "plain answer"


def test_split_multiple():
    text = "<thinking>T1</thinking><thought>T2</thought>Answer"
    ex = LLMThinkingExtractor()
    out = ex.split(text)
    assert len(out["thinking"]) == 2
    assert out["answer"] == "Answer"


# ---------------------------------------------------------------------------
# has_thinking / count
# ---------------------------------------------------------------------------


def test_has_thinking_true():
    assert LLMThinkingExtractor().has_thinking(_SIMPLE) is True


def test_has_thinking_false():
    assert LLMThinkingExtractor().has_thinking("no tags") is False


def test_count_zero():
    assert LLMThinkingExtractor().count("no tags") == 0


def test_count_one():
    assert LLMThinkingExtractor().count(_SIMPLE) == 1


def test_count_two():
    text = "<thinking>A</thinking><thinking>B</thinking>done"
    assert LLMThinkingExtractor().count(text) == 2


# ---------------------------------------------------------------------------
# Sorting by start offset
# ---------------------------------------------------------------------------


def test_extract_sorted_by_start():
    text = "<thought>first</thought><thinking>second</thinking>end"
    ex = LLMThinkingExtractor()
    blocks = ex.extract(text)
    assert blocks[0].start < blocks[1].start
    assert blocks[0].content == "first"
    assert blocks[1].content == "second"


# ---------------------------------------------------------------------------
# Edge cases
# ---------------------------------------------------------------------------


def test_empty_thinking_not_matched():
    ex = LLMThinkingExtractor()
    # The regex requires at least 1 char inside (.+?)
    blocks = ex.extract("<thinking></thinking>answer")
    assert len(blocks) == 0


def test_only_thinking_no_answer():
    ex = LLMThinkingExtractor()
    text = "<thinking>only reasoning</thinking>"
    out = ex.split(text)
    assert out["thinking"] == ["only reasoning"]
    assert out["answer"] == ""
