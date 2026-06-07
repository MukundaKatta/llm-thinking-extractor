"""Test package for llm-thinking-extractor.

Adds the ``src`` directory to ``sys.path`` so the tests import the real
package under a ``src/`` layout without requiring an editable install.  This
lets ``python3 -m unittest discover -s tests`` work out of the box.
"""

from __future__ import annotations

import sys
from pathlib import Path

_SRC = Path(__file__).resolve().parent.parent / "src"
if _SRC.is_dir() and str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))
