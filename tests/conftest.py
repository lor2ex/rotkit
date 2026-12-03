"""Pytest configuration and fixtures."""

from __future__ import annotations

import sys
from datetime import UTC, datetime
from pathlib import Path

import pytest


@pytest.fixture
def fixed_clock():
    """Return a fixed clock function for deterministic tests."""

    def clock() -> datetime:
        return datetime(2026, 1, 1, 12, 0, 0, tzinfo=UTC)

    return clock


@pytest.fixture
def tmp_detector(tmp_path: Path):
    """Create a temporary detector for testing."""
    detectors_dir = tmp_path / "detectors"
    detectors_dir.mkdir()
    (detectors_dir / "__init__.py").write_text("")

    sys.path.insert(0, str(tmp_path))
    yield detectors_dir
    sys.path.pop(0)
