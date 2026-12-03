"""blame.py: determine how old each TODO line is using git blame or mtime."""

from __future__ import annotations

import logging
import subprocess  # nosec B404
from datetime import UTC, datetime
from pathlib import Path

logger = logging.getLogger(__name__)

# Returned as the age source label.
AGE_SOURCE_GIT = "git"
AGE_SOURCE_MTIME = "mtime"


def _parse_porcelain(output: str, line_numbers: frozenset[int]) -> dict[int, int]:
    """Parse `git blame --porcelain` and extract author-time for requested lines.

    Porcelain emits the commit metadata block (including ``author-time``) only
    for the first line of a group, so the timestamp is remembered per commit
    hash and reused for the remaining lines of that group.

    Returns a mapping of {line_number: unix_timestamp}.
    Privacy: author-name and author-mail lines are intentionally ignored.

    Args:
        output: stdout from `git blame --porcelain`.
        line_numbers: Set of 1-based line numbers to collect.

    Returns:
        Dict mapping line_number -> unix epoch seconds.
    """
    timestamps: dict[int, int] = {}
    sha_times: dict[str, int] = {}
    current_sha: str | None = None
    current_line: int | None = None

    for raw_line in output.splitlines():
        # Content lines are tab-prefixed and are never metadata.
        if raw_line.startswith("\t"):
            continue

        # Header line: "<sha> <orig_line> <result_line> [<group_size>]"
        parts = raw_line.split()
        if (
            len(parts) >= 3
            and len(parts[0]) == 40
            and all(c in "0123456789abcdef" for c in parts[0])
        ):
            current_sha = parts[0]
            try:
                current_line = int(parts[2])
            except (ValueError, IndexError):
                current_line = None
            # Later groups for the same commit repeat only the header line.
            if current_sha in sha_times and current_line in line_numbers:
                timestamps[current_line] = sha_times[current_sha]
            continue

        # author-time key (epoch seconds); remember it per commit hash.
        if raw_line.startswith("author-time ") and current_sha is not None:
            try:
                ts = int(raw_line.split(None, 1)[1])
            except (ValueError, IndexError):
                continue
            sha_times[current_sha] = ts
            if current_line in line_numbers:
                timestamps[current_line] = ts
            continue

        # Intentionally skip: author, author-mail, author-tz, committer-*
        # so no personal data ever enters evidence.

    return timestamps


def line_ages(
    root: Path,
    relpath: str,
    line_numbers: list[int],
    now: datetime,
) -> dict[int, tuple[int, str]]:
    """Return age in days for each requested line number.

    Tries `git blame --porcelain` first; falls back to file mtime if git is
    unavailable, the file is untracked, or any line cannot be resolved.

    Args:
        root: Repository root (or any ancestor directory for the git call).
        relpath: Path to the file relative to *root*.
        line_numbers: 1-based line numbers to age.
        now: Current datetime (timezone-aware or naive UTC).

    Returns:
        Dict mapping line_number -> (age_days, age_source) where age_source
        is "git" or "mtime".  Lines that cannot be aged are absent from the
        result.
    """
    if not line_numbers:
        return {}

    result: dict[int, tuple[int, str]] = {}
    line_set = frozenset(line_numbers)

    # Ensure *now* is UTC-aware.
    if now.tzinfo is None:
        now = now.replace(tzinfo=UTC)

    # --- Try git blame ---
    git_timestamps: dict[int, int] = {}
    try:
        proc = subprocess.run(  # nosec B603 B607
            ["git", "blame", "--porcelain", relpath],
            cwd=root,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
            timeout=30,
        )
        if proc.returncode == 0:
            git_timestamps = _parse_porcelain(proc.stdout or "", line_set)
    except (OSError, subprocess.TimeoutExpired):
        pass

    for ln in line_numbers:
        if ln in git_timestamps:
            commit_dt = datetime.fromtimestamp(git_timestamps[ln], tz=UTC)
            age_days = max(0, (now - commit_dt).days)
            result[ln] = (age_days, AGE_SOURCE_GIT)

    # --- Fallback: mtime for lines not resolved by git ---
    missing = [ln for ln in line_numbers if ln not in result]
    if missing:
        abs_path = root / relpath
        mtime_days: int | None = None
        try:
            mtime_ts = abs_path.stat().st_mtime
            mtime_dt = datetime.fromtimestamp(mtime_ts, tz=UTC)
            mtime_days = max(0, (now - mtime_dt).days)
        except OSError:
            pass

        for ln in missing:
            if mtime_days is not None:
                result[ln] = (mtime_days, AGE_SOURCE_MTIME)

    return result
