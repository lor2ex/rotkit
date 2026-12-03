"""Rotkit models: frozen dataclasses for findings, context, and proposals."""

from __future__ import annotations

import hashlib
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Protocol


@dataclass(frozen=True)
class Severity:
    """Severity level derived from rot_score."""

    value: str

    def __init__(self, value: str):
        if value not in ("fresh", "aging", "decaying", "dead"):
            raise ValueError(f"Invalid severity: {value}")
        object.__setattr__(self, "value", value)

    def __str__(self) -> str:
        return self.value

    def __repr__(self) -> str:
        return f"Severity({self.value!r})"


@dataclass(frozen=True)
class ActionProposal:
    """A text-only proposed action."""

    kind: str
    summary: str
    body: str


class HttpClient(Protocol):
    """Protocol for HTTP clients."""

    def get(self, url: str, timeout: int = 10) -> bytes:
        """GET request. Must validate HTTPS, enforce timeout, size limit."""
        ...

    def close(self) -> None:
        """Clean up resources."""
        ...


@dataclass(frozen=True)
class ScanContext:
    """Context injected into detectors."""

    root: Path
    clock: Callable[[], datetime]
    http: HttpClient
    options: Mapping[str, str] = field(default_factory=dict)


@dataclass(frozen=True)
class Finding:
    """A detected item (a "tombstone")."""

    schema_version: str = "1.0"
    id: str = ""
    detector: str = ""
    subject: str = ""
    title: str = ""
    detail: str = ""
    rot_score: int = 0
    severity: str = ""
    evidence: Mapping[str, str | int | float | bool | None] = field(default_factory=dict)
    proposal: ActionProposal | None = None

    def __post_init__(self) -> None:
        if not (0 <= self.rot_score <= 100):
            raise ValueError(f"rot_score must be in [0, 100], got {self.rot_score}")
        if self.severity not in ("fresh", "aging", "decaying", "dead"):
            raise ValueError(f"severity must be one of fresh/aging/decaying/dead, got {self.severity}")

    @classmethod
    def with_id(cls, detector: str, subject: str, **kwargs) -> Finding:
        """Create a Finding with stable id."""
        id_hash = make_id(detector, subject)
        return cls(id=id_hash, detector=detector, subject=subject, **kwargs)


def make_id(detector: str, subject: str) -> str:
    """Generate stable id from detector and subject.

    Returns first 12 hex chars of sha256 hash.
    """
    text = f"{detector}\0{subject}"
    digest = hashlib.sha256(text.encode()).hexdigest()
    return digest[:12]


@dataclass(frozen=True)
class ScanResult:
    """Result of a scan."""

    findings: list[Finding] = field(default_factory=list)
    errors: list[dict[str, str]] = field(default_factory=list)
