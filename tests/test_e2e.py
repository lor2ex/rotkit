"""End-to-end tests for rotkit CLI."""

from __future__ import annotations

from pathlib import Path

from rotkit.cli import main
from rotkit.registry import discover


def test_e2e_scan_example_text(tmp_path: Path, capsys) -> None:
    """E2E: scan example detector with text output."""
    # Create an old_* file in temp dir.
    (tmp_path / "old_config.txt").write_text("test")

    # Discover and scan.
    discover()
    exit_code = main(["scan", "example", str(tmp_path), "--format", "text"])

    # Should succeed with 1 finding.
    assert exit_code == 1  # At least one finding at or above --fail-on (default: fresh=0)
    captured = capsys.readouterr()
    assert "old_config.txt" in captured.out
    assert "50/100" in captured.out or "50" in captured.out


def test_e2e_scan_example_json(tmp_path: Path, capsys) -> None:
    """E2E: scan example detector with JSON output."""
    (tmp_path / "old_data.json").write_text("{}")

    discover()
    exit_code = main(["scan", "example", str(tmp_path), "--format", "json"])

    assert exit_code == 1
    captured = capsys.readouterr()
    assert "schema_version" in captured.out
    assert "old_data.json" in captured.out


def test_e2e_list_detectors(capsys) -> None:
    """E2E: list detectors."""
    discover()
    exit_code = main(["list"])

    assert exit_code == 0
    captured = capsys.readouterr()
    assert "example" in captured.out


def test_e2e_scan_no_findings(tmp_path: Path) -> None:
    """E2E: scan with no old_* files returns exit code 0."""
    (tmp_path / "new_file.txt").write_text("test")

    discover()
    exit_code = main(["scan", "example", str(tmp_path)])

    assert exit_code == 0  # No findings >= --fail-on


def test_e2e_scan_unknown_detector() -> None:
    """E2E: scanning unknown detector exits 2."""
    discover()
    exit_code = main(["scan", "unknown_detector", "."])

    assert exit_code == 2


def test_e2e_scan_nonexistent_path() -> None:
    """E2E: scanning nonexistent path exits 2."""
    discover()
    exit_code = main(["scan", "example", "/nonexistent/path/xyz"])

    assert exit_code == 2


def test_e2e_scan_with_now(tmp_path: Path, capsys) -> None:
    """E2E: scan with --now argument."""
    (tmp_path / "old_test.txt").write_text("x")

    discover()
    exit_code = main([
        "scan", "example", str(tmp_path),
        "--format", "json",
        "--now", "2026-01-01T12:00:00+00:00"
    ])

    assert exit_code == 1
    captured = capsys.readouterr()
    assert "2026-01-01" in captured.out
