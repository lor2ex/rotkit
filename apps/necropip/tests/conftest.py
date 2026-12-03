"""Pytest configuration for necropip tests."""

from __future__ import annotations

import sys
from pathlib import Path

# Ensure necropip src is importable.
necropip_src = Path(__file__).parent.parent / "src"
if str(necropip_src) not in sys.path:
    sys.path.insert(0, str(necropip_src))
