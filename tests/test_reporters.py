"""Tests for rotkit reporters."""

from __future__ import annotations

import json
from datetime import UTC, datetime

from hypothesis import given, settings
from hypothesis import strategies as st

from rotkit.models import Finding, ScanResult
from rotkit.reporters import sanitize
from rotkit.reporters.html import render_html
from rotkit.reporters.json_ import render_json
from rotkit.reporters.text import render_text


class TestSanitize:
    """Tests for sanitize function."""

    def test_sanitize_simple(self) -> None:
        """Simple text passes through."""
        result = sanitize("hello world")
        assert "hello world" in result

    def test_sanitize_control_chars(self) -> None:
        """Control characters are removed."""
        text = "hello\x00world\x01test"
        result = sanitize(text)
        assert "\x00" not in result
        assert "\x01" not in result

    def test_sanitize_length_limit(self) -> None:
        """Text is limited to max length."""
        text = "x" * 1000
        result = sanitize(text, limit=100)
        assert len(result) <= 103  # 100 + "..."

    @given(text=st.text())
    @settings(max_examples=100, deadline=None)
    def test_prop_sanitize_no_control_chars(self, text: str) -> None:
        """P7: sanitize removes all control characters."""
        result = sanitize(text)
        for c in result:
            assert ord(c) >= 0x20 or c in "\t\n\r"

    @given(text=st.text(), limit=st.integers(min_value=1, max_value=1000))
    @settings(max_examples=100, deadline=None)
    def test_prop_sanitize_length_limited(self, text: str, limit: int) -> None:
        """P6: sanitize respects length limit."""
        result = sanitize(text, limit=limit)
        assert len(result) <= limit + 3  # Allow for "..."


class TestTextReporter:
    """Tests for text reporter."""

    def test_text_reporter_simple(self) -> None:
        """Text reporter renders findings."""
        findings = [
            Finding(
                detector="test",
                subject="file.txt",
                title="A finding",
                detail="Details",
                rot_score=50,
                severity="aging",
            ),
        ]
        result = ScanResult(findings=findings)
        text = render_text(result)
        assert "A finding" in text
        assert "file.txt" in text
        assert "50/100" in text


class TestJsonReporter:
    """Tests for JSON reporter."""

    def test_json_reporter_valid(self) -> None:
        """JSON reporter produces valid JSON."""
        findings = [
            Finding(
                detector="test",
                subject="file.txt",
                title="A finding",
                rot_score=50,
                severity="aging",
            ),
        ]
        result = ScanResult(findings=findings)
        now = datetime.now(UTC)
        json_str = render_json(result, now)

        # Should parse.
        data = json.loads(json_str)
        assert data["schema_version"] == "1.0"
        assert len(data["findings"]) == 1

    def test_json_reporter_findings_sorted(self) -> None:
        """JSON reporter sorts findings by score descending."""
        findings = [
            Finding(detector="test", subject="a", title="A", rot_score=10, severity="fresh"),
            Finding(detector="test", subject="b", title="B", rot_score=90, severity="dead"),
            Finding(detector="test", subject="c", title="C", rot_score=50, severity="decaying"),
        ]
        result = ScanResult(findings=findings)
        now = datetime.now(UTC)
        json_str = render_json(result, now)
        data = json.loads(json_str)

        scores = [f["rot_score"] for f in data["findings"]]
        assert scores == [90, 50, 10]

    @given(text=st.text())
    @settings(max_examples=50, deadline=None)
    def test_prop_json_reporter_deterministic(self, text: str) -> None:
        """P5: JSON reporter is deterministic (same findings -> same JSON)."""
        findings = [
            Finding(
                detector="test",
                subject=text[:50],
                title=text[:100],
                detail=text[:200],
                rot_score=50,
                severity="aging",
            ),
        ]
        result = ScanResult(findings=findings)
        now = datetime(2026, 1, 1, 12, 0, 0, tzinfo=UTC)

        json1 = render_json(result, now)
        json2 = render_json(result, now)
        assert json1 == json2


class TestHtmlReporter:
    """Tests for HTML reporter."""

    def test_html_reporter_valid(self) -> None:
        """HTML reporter produces valid HTML."""
        findings = [
            Finding(
                detector="test",
                subject="file.txt",
                title="A finding",
                rot_score=50,
                severity="aging",
            ),
        ]
        result = ScanResult(findings=findings)
        now = datetime.now(UTC)
        html = render_html(result, now)

        assert "<html" in html.lower()
        assert "</html>" in html.lower()
        assert "file.txt" in html
        assert "A finding" in html

    def test_html_reporter_csp_header(self) -> None:
        """HTML report includes CSP meta tag."""
        result = ScanResult()
        now = datetime.now(UTC)
        html = render_html(result, now)

        assert 'Content-Security-Policy' in html or "CSP" in html

    def test_html_reporter_no_script_tags(self) -> None:
        """HTML reporter never includes script tags."""
        result = ScanResult()
        now = datetime.now(UTC)
        html = render_html(result, now)

        assert "<script" not in html.lower()

    @given(text=st.text(min_size=0, max_size=100))
    @settings(max_examples=50, deadline=None)
    def test_prop_html_reporter_no_unescaped_input(self, text: str) -> None:
        """P7: HTML reporter with arbitrary text has no raw script tags."""
        findings = [
            Finding(
                detector="test",
                subject=text,
                title=text,
                detail=text,
                rot_score=50,
                severity="aging",
            ),
        ]
        result = ScanResult(findings=findings)
        now = datetime.now(UTC)
        html = render_html(result, now)

        # Should not contain raw <script from input.
        # (Jinja2 autoescape should handle this, but let's verify.)
        if "<script" in text:
            # If input contains <script, it should be escaped in output.
            assert "&lt;script" in html or "<" not in text
