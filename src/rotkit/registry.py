"""Detector registry: auto-discovery and entry point loading."""

from __future__ import annotations

import importlib.metadata
import pkgutil
from typing import Any

_registry: dict[str, Any] = {}
_discovery_errors: list[str] = []


def register(cls: type) -> type:
    """Decorator to register a detector.

    Args:
        cls: Detector class with `name` attr and `scan(ctx)` method.

    Returns:
        Unmodified class.

    Raises:
        ValueError if name is not a string or already registered.
    """
    if not hasattr(cls, "name"):
        raise ValueError(f"Detector {cls.__name__} has no 'name' attribute")
    name = cls.name
    if not isinstance(name, str):
        raise ValueError(f"Detector name must be str, got {type(name).__name__}")
    if name in _registry:
        raise ValueError(f"Detector {name!r} already registered")
    _registry[name] = cls
    return cls


def get(name: str) -> Any:
    """Get a registered detector by name.

    Args:
        name: Detector name.

    Returns:
        Detector class (callable).

    Raises:
        KeyError if not found.
    """
    if name not in _registry:
        raise KeyError(f"Unknown detector: {name!r}")
    return _registry[name]


def all_detectors() -> dict[str, Any]:
    """Get all registered detectors.

    Returns:
        Dict mapping name -> detector class.
    """
    return dict(_registry)


def discovery_errors() -> list[str]:
    """Get import errors recorded during the last discover() run.

    Returns:
        List of "<module>: <error>" strings; empty when discovery was clean.
    """
    return list(_discovery_errors)


def discover() -> None:
    """Discover and load all detectors.

    Loads detectors from:
    1. rotkit's own detectors/ package (via pkgutil)
    2. Entry point group 'rotkit.detectors' (via importlib.metadata)

    Import failures are recorded in discovery_errors() and never abort
    discovery of the remaining detectors.
    """
    _discovery_errors.clear()

    # Load from rotkit's detectors package.
    try:
        import rotkit.detectors as detectors_pkg

        for _, name, ispkg in pkgutil.walk_packages(
            path=detectors_pkg.__path__, prefix=f"{detectors_pkg.__name__}."
        ):
            if not ispkg:
                try:
                    __import__(name)
                except Exception as exc:
                    _discovery_errors.append(f"{name}: {exc}")
    except (ImportError, AttributeError) as exc:
        _discovery_errors.append(f"rotkit.detectors: {exc}")

    # Load from entry points.
    try:
        eps = importlib.metadata.entry_points()
        for ep in eps.select(group="rotkit.detectors"):
            try:
                __import__(ep.value)
            except Exception as exc:
                _discovery_errors.append(f"{ep.value}: {exc}")
    except Exception as exc:
        _discovery_errors.append(f"entry_points: {exc}")