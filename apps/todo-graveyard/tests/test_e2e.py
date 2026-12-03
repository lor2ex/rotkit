"""End-to-end tests for todo-graveyard CLI."""

from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path

import pytest

from rotkit.cli import main as rotkit_main
from rotkit.registry import _registry, discover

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


def _init_repo(path: Path) -> None:
    for cmd in [
        ["git", "init"],
        ["git", "config", "user.email", "test@test.example"],
        ["git", "config", "user.name", "Test User"],
    ]:
        subprocess.run(cmd, cwd=path, capture_output=True, check=True)


def _commit(path: Path, filename: str, content: str, iso_date: str) -> None:
    (path / filename).write_text(content, encoding="utf-8")
    env = {
        **os.environ,
        "GIT_AUTHOR_DATE": iso_date,
        "GIT_COMMITTER_DATE": iso_date,
    }
    subprocess.run(["git", "add", filename], cwd=path, capture_output=True, check=True)
    subprocess.run(
        ["git", "commit", "--no-gpg-sign", "-m", f"add {filename}"],
        cwd=path, capture_output=True, check=True, env=env,
    )


requires_git = pytest.mark.skipif(
    not _git_available(),
    reason="git not available in this environment",
)


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------

def _fresh_discover():
    """Ensure detector is registered (idempotent)."""
    if "todo-graveyard" not in _registry:
        discover()


@requires_git
def test_e2e_exit_code_and_json(tmp_path):
    """E2E: exit code correct, JSON output valid, no author names/emails."""
    _init_repo(tmp_path)
    _commit(
        tmp_path, "code.py",
        "# TODO: very old thing\n# FIXME: also old\npass\n",
        "2020-01-01T00:00:00+00:00",
    )
    _fresh_discover()

    out_file = tmp_path / "report.json"
    exit_code = rotkit_main([
        "scan", "todo-graveyard",
        str(tmp_path),
        "--format", "json",
        "--out", str(out_file),
        "--now", "2025-01-01T00:00:00+00:00",
    ])

    # Exit code 0 or 1 (findings exist).
    assert exit_code in (0, 1)

    # Valid JSON.
    assert out_file.exists()
    data = json.loads(out_file.read_text())
    assert "findings" in data
    findings = data["findings"]
    assert len(findings) >= 2

    # All findings from correct detector.
    for f in findings:
        assert f["detector"] == "todo-graveyard"

    # No author names or emails anywhere in the JSON output.
    raw = out_file.read_text()
    # The git config used "Test User" / "test@test.example" — must not appear.
    assert "Test User" not in raw
    assert "test@test.example" not in raw


@requires_git
def test_e2e_old_todos_score_higher(tmp_path):
    """Old TODOs score higher than fresh ones."""
    _init_repo(tmp_path)
    _commit(
        tmp_path, "old.py",
        "# TODO: very old problem\n",
        "2019-01-01T00:00:00+00:00",
    )
    _commit(
        tmp_path, "new.py",
        "# TODO: brand new problem\n",
        "2024-12-01T00:00:00+00:00",
    )
    _fresh_discover()

    out_file = tmp_path / "report.json"
    rotkit_main([
        "scan", "todo-graveyard",
        str(tmp_path),
        "--format", "json",
        "--out", str(out_file),
        "--now", "2025-01-01T00:00:00+00:00",
    ])

    data = json.loads(out_file.read_text())
    findings = {f["subject"].split(":")[0]: f for f in data["findings"]}
    assert "old.py" in findings
    assert "new.py" in findings
    assert findings["old.py"]["rot_score"] > findings["new.py"]["rot_score"]


def test_e2e_no_git_mtime_fallback(tmp_path):
    """Without git, mtime fallback works and produces valid output."""
    # Non-git directory.
    (tmp_path / "code.py").write_text("# TODO: needs attention\n")
    _fresh_discover()

    out_file = tmp_path / "report.json"
    exit_code = rotkit_main([
        "scan", "todo-graveyard",
        str(tmp_path),
        "--format", "json",
        "--out", str(out_file),
    ])

    assert exit_code in (0, 1)
    data = json.loads(out_file.read_text())
    assert "findings" in data
    for f in data["findings"]:
        assert f["evidence"]["age_source"] == "mtime"


@requires_git
def test_e2e_deterministic_order(tmp_path):
    """Running the scan twice produces the same order."""
    _init_repo(tmp_path)
    _commit(
        tmp_path, "a.py",
        "# FIXME: alpha\n# TODO: beta\n# HACK: gamma\n",
        "2021-06-01T00:00:00+00:00",
    )
    _fresh_discover()

    def run() -> list:
        out_file = tmp_path / "out.json"
        rotkit_main([
            "scan", "todo-graveyard", str(tmp_path),
            "--format", "json", "--out", str(out_file),
            "--now", "2025-01-01T00:00:00+00:00",
        ])
        return [f["subject"] for f in json.loads(out_file.read_text())["findings"]]

    assert run() == run()
