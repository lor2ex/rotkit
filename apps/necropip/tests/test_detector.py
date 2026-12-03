"""Tests for necropip detector."""

from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path
from tempfile import TemporaryDirectory

from necropip.detector import NecropipDetector

from rotkit.models import ScanContext
from rotkit.safe_io import FakeHttp


def test_detector_basic():
    """Detector runs and produces findings."""
    with TemporaryDirectory() as tmpdir:
        tmppath = Path(tmpdir)

        # Create a requirements.txt with a few packages.
        (tmppath / "requirements.txt").write_text("""
requests==2.28.1
django>=3.0
nose
""")

        # Create fake HTTP responses.
        http = FakeHttp({
            "https://pypi.org/pypi/requests/json": b'{"info": {"version": "2.31.0", "classifiers": []}, "releases": {"2.31.0": [{"upload_time_iso_8601": "2024-11-15T10:30:00Z", "yanked": false}]}}',
            "https://pypi.org/pypi/django/json": b'{"info": {"version": "5.0", "classifiers": []}, "releases": {"5.0": [{"upload_time_iso_8601": "2024-01-01T00:00:00Z", "yanked": false}]}}',
            "https://pypi.org/pypi/nose/json": b'{"info": {"version": "1.3.7", "classifiers": ["Development Status :: 7 - Inactive"]}, "releases": {"1.3.7": [{"upload_time_iso_8601": "2016-01-01T00:00:00Z", "yanked": false}]}}',
        })

        detector = NecropipDetector()
        ctx = ScanContext(
            root=tmppath,
            clock=lambda: datetime(2024, 12, 1, 12, 0, 0, tzinfo=UTC),
            http=http,
            options={},
        )

        findings = list(detector.scan(ctx))
        http.close()

        # Should have at least 3 findings.
        assert len(findings) >= 3

        # All should have subject = package name.
        subjects = {f.subject for f in findings}
        assert "requests" in subjects
        assert "django" in subjects
        assert "nose" in subjects

        # Nose should be marked inactive/dead.
        nose_finding = next(f for f in findings if f.subject == "nose")
        assert nose_finding.severity in ("decaying", "dead")
