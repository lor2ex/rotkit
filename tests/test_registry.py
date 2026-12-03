"""Tests for rotkit.registry."""

from __future__ import annotations

from rotkit.models import ScanContext
from rotkit.registry import all_detectors, discover, get, register


def test_register_detector() -> None:
    """Registering a detector works."""

    @register
    class TestDetector:
        name = "test_detector"

        def scan(self, ctx: ScanContext):
            return []

    # Check it's in registry.
    assert "test_detector" in all_detectors()
    assert get("test_detector") == TestDetector


def test_register_duplicate_raises() -> None:
    """Registering duplicate name raises ValueError."""

    @register
    class Detector1:
        name = "dup_name"

        def scan(self, ctx: ScanContext):
            return []

    try:

        @register
        class Detector2:
            name = "dup_name"

            def scan(self, ctx: ScanContext):
                return []

        raise AssertionError("Should have raised")
    except ValueError as e:
        assert "already registered" in str(e)


def test_get_unknown_raises() -> None:
    """Getting unknown detector raises KeyError."""
    try:
        get("unknown_detector_xyz")
        raise AssertionError("Should have raised")
    except KeyError:
        pass


def test_discover_example() -> None:
    """Discover finds the example detector."""
    discover()
    detectors = all_detectors()
    assert "example" in detectors
