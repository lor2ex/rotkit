"""discovery.py: enumerate text files for scanning."""

from __future__ import annotations

import logging
import subprocess  # nosec B404
from collections.abc import Iterator
from pathlib import Path

from rotkit.safe_io import FILE_MAX_BYTES, confine

logger = logging.getLogger(__name__)

# Directories to skip during walking.
_SKIP_DIRS = frozenset({
    ".git", "node_modules", ".venv", "venv", "__pycache__", "dist", "build",
})


def _is_git_repo(root: Path) -> bool:
    """Return True if *root* is inside a git repository."""
    try:
        result = subprocess.run(  # nosec B603 B607
            ["git", "rev-parse", "--is-inside-work-tree"],
            cwd=root,
            capture_output=True,
            text=True,
            check=False,
            timeout=10,
        )
        return result.returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False


def _git_files(root: Path) -> Iterator[Path]:
    """Yield tracked files from `git ls-files` output."""
    try:
        result = subprocess.run(  # nosec B603 B607
            ["git", "ls-files", "-z"],
            cwd=root,
            capture_output=True,
            check=False,
            timeout=30,
        )
        if result.returncode != 0:
            return
        for entry in result.stdout.split(b"\x00"):
            if not entry:
                continue
            rel = entry.decode("utf-8", errors="replace")
            confined = confine(root, rel)
            if confined is None:
                continue
            if confined.is_file():
                yield confined
    except (OSError, subprocess.TimeoutExpired):
        return


def _walk_files(root: Path) -> Iterator[Path]:
    """Walk *root* recursively, skipping unwanted directories."""
    root_resolved = root.resolve()
    stack = [root_resolved]
    while stack:
        current = stack.pop()
        try:
            for entry in current.iterdir():
                if entry.is_dir():
                    if entry.name in _SKIP_DIRS:
                        continue
                    confined = confine(root_resolved, entry)
                    if confined is None:
                        continue
                    stack.append(entry)
                elif entry.is_file():
                    yield entry
        except (PermissionError, OSError):
            continue


def find_files(root: Path) -> Iterator[Path]:
    """Enumerate text files under *root* suitable for TODO scanning.

    Uses `git ls-files` when inside a git repository so untracked and
    ignored files are skipped automatically.  Falls back to a directory
    walk otherwise.

    Skips:
      - directories in _SKIP_DIRS (.git, node_modules, .venv, etc.)
      - binary files (NUL byte in the first 8 KB)
      - files > 1 MB
      - paths that escape root (via confine)

    Args:
        root: Scan root directory.

    Yields:
        Absolute Path objects for each candidate file.
    """
    root = root.resolve()
    if _is_git_repo(root):
        source = _git_files(root)
    else:
        source = _walk_files(root)

    for path in source:
        # Size check.
        try:
            if path.stat().st_size > FILE_MAX_BYTES:
                continue
        except OSError:
            continue

        # Confinement check (defensive).
        try:
            rel = path.relative_to(root)
        except ValueError:
            continue
        if confine(root, rel) is None:
            continue

        # Binary check: NUL byte in first 8 KB.
        try:
            with open(path, "rb") as fh:
                chunk = fh.read(8192)
            if b"\x00" in chunk:
                continue
        except OSError:
            continue

        yield path
