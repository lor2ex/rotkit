"""End-to-end tests for necropip."""

from __future__ import annotations

import json
from pathlib import Path
from tempfile import TemporaryDirectory

from rotkit.cli import main as rotkit_main
from rotkit.registry import discover


def test_e2e_scan_messy_requirements():
    """E2E: scan messy_requirements.txt with necropip detector."""
    discover()

    fixture_path = Path(__file__).parent / "fixtures" / "messy_requirements.txt"
    assert fixture_path.exists(), f"Fixture not found: {fixture_path}"

    # Create temp output file.
    with TemporaryDirectory() as tmpdir:
        tmppath = Path(tmpdir)
        output_file = tmppath / "report.json"

        # Run necropip scan on the fixture.
        exit_code = rotkit_main([
            "scan", "necropip",
            str(fixture_path.parent),
            "--format", "json",
            "--out", str(output_file),
        ])

        # Should find at least some issues.
        assert exit_code in (0, 1)

        # Output file should exist and be valid JSON.
        assert output_file.exists(), "Output file not created"
        data = json.loads(output_file.read_text())

        # Should have findings.
        assert "findings" in data
        assert len(data["findings"]) > 0

        # All findings should have detector = "necropip".
        for finding in data["findings"]:
            assert finding["detector"] == "necropip"
