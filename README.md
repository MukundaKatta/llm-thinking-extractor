# llm-thinking-extractor

[![CI](https://github.com/MukundaKatta/llm-thinking-extractor/actions/workflows/ci.yml/badge.svg)](https://github.com/MukundaKatta/llm-thinking-extractor/actions/workflows/ci.yml)
[![Python](https://img.shields.io/badge/python-3.9%2B-blue.svg)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)

Extract or strip chain-of-thought ("thinking") blocks from LLM output.

Many language models emit internal reasoning inside XML-style tags such as
`<thinking>...</thinking>` before their final answer. This tiny, dependency-free
library finds those blocks, hands you their contents, and gives you the clean
answer with the reasoning removed.

- Zero runtime dependencies (standard library only).
- Recognises several common tag variants out of the box, and any custom tag you
  pass.
- Handles multi-line blocks, tag attributes (`<thinking type="...">`), nested
  tag variants, and mixed-case tags.
- Fully type-hinted and ships a `py.typed` marker.

## Install

```bash
pip install llm-thinking-extractor
```

## Quick start

```python
from llm_thinking_extractor import LLMThinkingExtractor

text = "<thinking>Let me work this out: 6 * 7 = 42.</thinking>The answer is 42."

ex = LLMThinkingExtractor()

ex.strip(text)
# 'The answer is 42.'

ex.extract_first_content(text)
# 'Let me work this out: 6 * 7 = 42.'

ex.split(text)
# {'thinking': ['Let me work this out: 6 * 7 = 42.'], 'answer': 'The answer is 42.'}

ex.has_thinking(text)
# True

ex.count(text)
# 1
```

### Working with `ThinkingBlock` objects

```python
from llm_thinking_extractor import LLMThinkingExtractor

ex = LLMThinkingExtractor()
blocks = ex.extract(
    "<thinking>step one</thinking>"
    "<reasoning>step two</reasoning>"
    "Final answer."
)

for b in blocks:
    print(b.index, b.tag, repr(b.content), b.start, b.end)
# 0 thinking 'step one' 0 ...
# 1 reasoning 'step two' ... ...
```

Each `ThinkingBlock` is a frozen dataclass with these fields:

| Field     | Type  | Description                                            |
| --------- | ----- | ------------------------------------------------------ |
| `tag`     | `str` | Tag name without angle brackets, e.g. `"thinking"`.    |
| `content` | `str` | Text inside the tags (whitespace-stripped by default). |
| `index`   | `int` | Zero-based position among all blocks in the text.       |
| `start`   | `int` | Character offset of the opening tag in the input.       |
| `end`     | `int` | Character offset just past the closing tag.             |

### Custom and restricted tag sets

```python
from llm_thinking_extractor import LLMThinkingExtractor

# Only look for a single custom tag.
ex = LLMThinkingExtractor(tags=["scratchpad"])
ex.extract_first_content("<scratchpad>working...</scratchpad>Done")
# 'working...'

# Keep the raw whitespace inside each block.
raw = LLMThinkingExtractor(strip_whitespace=False)
raw.extract("<thinking>  padded  </thinking>x")[0].content
# '  padded  '

# Preserve paragraph spacing where blocks were removed.
ex = LLMThinkingExtractor()
ex.strip("<thinking>a</thinking>middle<thinking>b</thinking>end", keep_newlines=True)
# 'middle\nend'
```

### Default tags

When no `tags` argument is given, the extractor scans for:

`thinking`, `thought`, `reasoning`, `scratchpad`, `chain_of_thought`,
`antml:thinking`

Matching is case-insensitive, and opening tags may carry attributes
(`<thinking type="extended">`). When tag variants are nested — for example a
`<thought>` block inside a `<thinking>` block — only the outermost block is
reported, so nested reasoning is never double-counted.

## API

### `LLMThinkingExtractor(tags=None, *, strip_whitespace=True)`

Create an extractor.

- `tags`: list of tag names to scan for. Defaults to the set above.
- `strip_whitespace`: when `True` (default), each block's `content` has leading
  and trailing whitespace stripped.

Methods:

| Method                          | Returns                  | Description                                                              |
| ------------------------------- | ------------------------ | ------------------------------------------------------------------------ |
| `extract(text)`                 | `list[ThinkingBlock]`    | All blocks, in document order; nested blocks collapsed to the outermost. |
| `extract_first(text)`           | `ThinkingBlock \| None`  | First block, or `None`.                                                  |
| `extract_content(text)`         | `list[str]`              | Just the content strings of every block.                                |
| `extract_first_content(text)`   | `str \| None`            | Content of the first block, or `None`.                                  |
| `strip(text, *, keep_newlines=False)` | `str`              | Text with all blocks removed (outer whitespace trimmed).                |
| `split(text)`                   | `dict`                   | `{"thinking": [...], "answer": str}`.                                   |
| `has_thinking(text)`            | `bool`                   | Whether any block is present.                                            |
| `count(text)`                   | `int`                    | Number of blocks.                                                       |
| `tags()`                        | `list[str]`              | Copy of the configured tag names.                                       |

## Development

Run the test suite with the standard library — no third-party packages needed:

```bash
python -m unittest discover -s tests
```

Optional linting/formatting (requires the `dev` extra):

```bash
pip install -e ".[dev]"
ruff check src tests
ruff format --check src tests
```

## License

MIT — see [LICENSE](LICENSE).
