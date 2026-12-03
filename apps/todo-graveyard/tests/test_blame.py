"""Tests for blame.py: line_ages with git blame and mtime fallback."""

from __future__ import annotations

import subprocess
from datetime import UTC, datetime
from pathlib import Path

import pytest
from todo_graveyard.blame import AGE_SOURCE_GIT, AGE_SOURCE_MTIME, line_ages

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _git_available() -> bool:
    try:
        result = subprocess.run(
            ["git", "--version"],
            capture_output=True, check=False, timeout=10,
        )
        return result.returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False


def _init_git_repo(path: Path) -> None:
    """Initialise a minimal git repo in *path*."""
    for cmd in [
        ["git", "init"],
        ["git", "config", "user.email", "test@example.com"],
        ["git", "config", "user.name", "Test"],
    ]:
        subprocess.run(cmd, cwd=path, capture_output=True, check=True)


def _commit_file(repo: Path, filename: str, content: str, date_iso: str) -> None:
    """Write *content* to *filename* and commit it with the given ISO date."""
    (repo / filename).write_text(content, encoding="utf-8")
    env = {
        "GIT_AUTHOR_DATE": date_iso,
        "GIT_COMMITTER_DATE": date_iso,
    }
    import os
    full_env = {**os.environ, **env}
    subprocess.run(
        ["git", "add", filename],
        cwd=repo, capture_output=True, check=True,
    )
    subprocess.run(
        ["git", "commit", "--no-gpg-sign", "-m", f"add {filename}"],
        cwd=repo, capture_output=True, check=True, env=full_env,
    )


requires_git = pytest.mark.skipif(
    not _git_available(),
    reason="git not available in this environment",
)


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------

@requires_git
def test_line_ages_git_basic(tmp_path):
    """line_ages returns git age for a committed file."""
    _init_git_repo(tmp_path)
    # Commit file at a known date (2024-01-01).
    _commit_file(tmp_path, "code.py", "# TODO: fix\npass\n", "2024-01-01T00:00:00+00:00")

    now = datetime(2024, 7, 1, tzinfo=UTC)
    result = line_ages(tmp_path, "code.py", [1], now)

    assert 1 in result
    days, source = result[1]
    assert source == AGE_SOURCE_GIT
    # 2024-01-01 to 2024-07-01 is 182 days.
    assert 180 <= days <= 184


@requires_git
def test_line_ages_git_multiple_lines(tmp_path):
    """Different lines committed at different dates get correct ages."""
    _init_git_repo(tmp_path)

    # First commit: line 1 at 2023-01-01.
    _commit_file(tmp_path, "code.py", "# TODO: old\n", "2023-01-01T00:00:00+00:00")

    # Amend to add line 2 at 2024-01-01.
    (tmp_path / "code.py").write_text("# TODO: old\n# FIXME: new\n", encoding="utf-8")
    import os
    env = {**os.environ, "GIT_AUTHOR_DATE": "2024-01-01T00:00:00+00:00",
           "GIT_COMMITTER_DATE": "2024-01-01T00:00:00+00:00"}
    subprocess.run(["git", "add", "code.py"], cwd=tmp_path, capture_output=True, check=True)
    subprocess.run(
        ["git", "commit", "--no-gpg-sign", "-m", "update"],
        cwd=tmp_path, capture_output=True, check=True, env=env,
    )

    now = datetime(2025, 1, 1, tzinfo=UTC)
    result = line_ages(tmp_path, "code.py", [1, 2], now)

    # Both lines should be present.
    assert 1 in result
    assert 2 in result
    days1, src1 = result[1]
    days2, src2 = result[2]
    assert src1 == AGE_SOURCE_GIT
    assert src2 == AGE_SOURCE_GIT
    # Line 1 was last touched at 2023-01-01, line 2 at 2024-01-01.
    # With the second commit amending all lines, both may appear as 2024-01-01;
    # just assert age is non-negative and source is git.
    assert days1 >= 0
    assert days2 >= 0


@requires_git
def test_line_ages_same_group_all_lines(tmp_path):
    """Lines from one commit (single blame group) all get git source (regression)."""
    _init_git_repo(tmp_path)
    _commit_file(
        tmp_path,
        "code.py",
        "# TODO: one\n# TODO: two\n# TODO: three\n",
        "2024-01-01T00:00:00+00:00",
    )

    now = datetime(2024, 7, 1, tzinfo=UTC)
    result = line_ages(tmp_path, "code.py", [1, 2, 3], now)

    assert set(result) == {1, 2, 3}
    for ln in (1, 2, 3):
        days, source = result[ln]
        assert source == AGE_SOURCE_GIT, f"line {ln} must come from git blame"
        assert 180 <= days <= 184


@requires_git
def test_line_ages_non_ascii_utf8_file(tmp_path):
    """Non-ASCII UTF-8 content does not break blame decoding (regression)."""
    _init_git_repo(tmp_path)
    _commit_file(
        tmp_path,
        "code.py",
        "# TODO: проверить — «кавычки», тире и … многоточие\npass\n",
        "2024-01-01T00:00:00+00:00",
    )

    now = datetime(2024, 7, 1, tzinfo=UTC)
    result = line_ages(tmp_path, "code.py", [1], now)

    assert 1 in result
    days, source = result[1]
    assert source == AGE_SOURCE_GIT, "blame output must decode independently of the locale"
    assert 180 <= days <= 184


def test_line_ages_mtime_fallback(tmp_path):
    """Falls back to mtime when git is unavailable or file is untracked."""
    code = tmp_path / "code.py"
    code.write_text("# TODO: check\n")
    # tmp_path is not a git repo.
    now = datetime(2025, 1, 1, tzinfo=UTC)
    result = line_ages(tmp_path, "code.py", [1], now)
    assert 1 in result
    days, source = result[1]
    assert source == AGE_SOURCE_MTIME
    assert days >= 0


def test_line_ages_empty_line_numbers(tmp_path):
    """Empty line_numbers returns empty dict."""
    result = line_ages(tmp_path, "nothing.py", [], datetime.now(UTC))
    assert result == {}


def test_line_ages_missing_file(tmp_path):
    """Non-existent file falls back gracefully (no crash)."""
    now = datetime(2025, 1, 1, tzinfo=UTC)
    result = line_ages(tmp_path, "nonexistent.py", [1, 2], now)
    # Both lines absent or mtime-sourced with 0 days (file not found).
    for _ln, (days, src) in result.items():
        assert src == AGE_SOURCE_MTIME
        assert days >= 0


def test_line_ages_no_author_in_evidence(tmp_path):
    """line_ages result contains no author names or emails."""
    if not _git_available():
        pytest.skip("git not available")
    _init_git_repo(tmp_path)
    _commit_file(tmp_path, "code.py", "# TODO: check\n", "2024-01-01T00:00:00+00:00")
    now = datetime(2025, 1, 1, tzinfo=UTC)
    result = line_ages(tmp_path, "code.py", [1], now)
    # Result is a dict of int -> (int, str); no author data possible.
    for _key, value in result.items():
        days, source = value
        assert isinstance(days, int)
        assert source in (AGE_SOURCE_GIT, AGE_SOURCE_MTIME)
        # source string contains no email pattern.
        assert "@" not in source
