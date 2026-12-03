"""Pytest configuration for todo-graveyard tests."""

from __future__ import annotations

import sys
from pathlib import Path

# Ensure todo_graveyard src is importable.
_src = Path(__file__).parent.parent / "src"
if str(_src) not in sys.path:
    sys.path.insert(0, str(_src))
