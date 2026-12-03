"""Parser for Python dependency files."""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from packaging.requirements import InvalidRequirement, Requirement

# PEP 503 canonical name regex
CANONICAL_NAME_REGEX = re.compile(r"^[a-z0-9]([a-z0-9._-]*[a-z0-9])?$")

MAX_DEPS = 200


@dataclass(frozen=True)
class Dep:
    """A parsed dependency."""

    name: str  # Canonical name
    specifier: str  # e.g. ">=1.0,<2.0" or ""
    pinned_version: str | None  # Exact version if pinned with ==, else None


def canonicalize_name(name: str) -> str:
    """Canonicalize package name per PEP 503.

    Replace runs of [-_.] with a single dash, lowercase.
    """
    return re.sub(r"[-_.]+", "-", name).lower()


def parse_requirements(text: str) -> tuple[list[Dep], list[str]]:
    """Parse requirements text.

    Args:
        text: Requirements file content.

    Returns:
        (list of Dep, list of warning strings)

    Never raises; warnings are recorded instead.
    """
    deps = []
    warnings = []

    for i, line in enumerate(text.splitlines(), 1):
        # Strip and skip blank lines and comments.
        line = line.strip()
        if not line or line.startswith("#"):
            continue

        # Skip options.
        if line.startswith("-"):
            warnings.append(f"Line {i}: option or flag skipped: {line[:50]}")
            continue

        # Try to parse as requirement.
        try:
            req = Requirement(line)
        except InvalidRequirement as e:
            warnings.append(f"Line {i}: invalid requirement: {str(e)[:100]}")
            continue

        # Extract name and validate.
        name = canonicalize_name(req.name)
        if not CANONICAL_NAME_REGEX.match(name):
            warnings.append(f"Line {i}: invalid package name after canonicalization: {name}")
            continue

        # Extract specifier and pinned version.
        specifier_str = str(req.specifier)

        # Check if pinned with ==.
        pinned_version = None
        if specifier_str.startswith("=="):
            pinned_version = specifier_str[2:].strip()

        # Check for URL/VCS (markers).
        if req.url:
            warnings.append(f"Line {i}: URL/VCS reference skipped: {name}")
            continue

        # Warn if at capacity.
        if len(deps) >= MAX_DEPS:
            warnings.append(f"Line {i}: reached dependency limit ({MAX_DEPS}), truncating")
            break

        deps.append(Dep(name=name, specifier=specifier_str, pinned_version=pinned_version))

    return deps, warnings


def parse_requirements_file(path: Path) -> tuple[list[Dep], list[str]]:
    """Parse a requirements file.

    Args:
        path: Path to requirements file.

    Returns:
        (list of Dep, list of warning strings)

    Never raises.
    """
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
        return parse_requirements(text)
    except Exception as e:
        return [], [f"Failed to read {path}: {str(e)[:100]}"]
