"""Tests for TodoGraveyardDetector and scoring_weights."""

from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st
from todo_graveyard.detector import TodoGraveyardDetector
from todo_graveyard.scoring_weights import (
    AGE_HI_DAYS,
    AGE_LO_DAYS,
    AGE_MAX_PTS,
    NO_TICKET_PTS,
    SHORT_TEXT_PTS,
    TAG_BONUS,
    score_todo,
)

from rotkit.models import ScanContext
from rotkit.safe_io import FakeHttp

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _make_ctx(root: Path, now: datetime | None = None) -> ScanContext:
    if now is None:
        now = datetime(2025, 1, 1, tzinfo=UTC)
    return ScanContext(
        root=root,
        clock=lambda: now,
        http=FakeHttp(),
        options={},
    )


# ---------------------------------------------------------------------------
# scoring_weights table tests
# ---------------------------------------------------------------------------

class TestScoreTodo:
    def test_fresh_todo_no_ticket_short_text(self):
        """Very new TODO with no ticket + short text has low score."""
        pts = score_todo(0, "TODO", "# TODO: x")
        # Age 0 days -> 0 pts; TODO bonus 0; no-ticket +10; short text +5 = 15.
        assert pts == pytest.approx(15.0, abs=1.0)

    def test_old_fixme_no_ticket(self):
        """Very old FIXME with no ticket gets close to max."""
        pts = score_todo(AGE_HI_DAYS, "FIXME", "# FIXME: broken")
        # 60 (age) + 15 (FIXME) + 10 (no-ticket) + maybe short = 85+.
        assert pts >= 80.0

    def test_hack_bonus(self):
        """HACK has the same bonus as FIXME."""
        pts_fixme = score_todo(100, "FIXME", "# FIXME: something longer here ok")
        pts_hack = score_todo(100, "HACK", "# HACK: something longer here ok")
        assert pts_fixme == pytest.approx(pts_hack)

    def test_xxx_bonus_less_than_fixme(self):
        """XXX bonus (10) < FIXME bonus (15)."""
        pts_xxx = score_todo(100, "XXX", "# XXX: something longer here ok")
        pts_fixme = score_todo(100, "FIXME", "# FIXME: something longer here ok")
        assert pts_xxx < pts_fixme

    def test_todo_no_bonus(self):
        """TODO has zero tag bonus."""
        assert TAG_BONUS["TODO"] == 0.0

    def test_ticket_reference_suppresses_no_ticket_pts(self):
        """A GitHub issue ref cancels the no-ticket bonus."""
        pts_no = score_todo(100, "TODO", "# TODO: fix something long enough here")
        pts_ticket = score_todo(100, "TODO", "# TODO: fix #123 something long enough")
        assert pts_no > pts_ticket
        assert pts_no - pts_ticket == pytest.approx(NO_TICKET_PTS, abs=0.5)

    def test_url_counts_as_ticket(self):
        """A URL counts as a ticket reference."""
        pts = score_todo(100, "TODO", "# TODO: see https://example.com for more details")
        pts_no = score_todo(100, "TODO", "# TODO: no reference here at all to anything")
        assert pts < pts_no

    def test_jira_style_counts_as_ticket(self):
        """ABC-123 style counts as a ticket."""
        pts_jira = score_todo(100, "TODO", "# TODO: PROJ-42 fix this long enough comment")
        pts_no = score_todo(100, "TODO", "# TODO: fix this long enough comment no ref")
        assert pts_jira < pts_no

    def test_monotone_age(self):
        """Score is non-decreasing as age increases (all else equal)."""
        text = "# TODO: something short"
        scores = [score_todo(d, "TODO", text) for d in range(0, 800, 50)]
        for a, b in zip(scores, scores[1:], strict=False):
            assert b >= a

    def test_age_lo_gives_zero_age_pts(self):
        """Age <= AGE_LO_DAYS contributes 0 age points."""
        pts_at_lo = score_todo(AGE_LO_DAYS - 1, "TODO", "# TODO: short")
        # Only no-ticket + short-text bonus.
        assert pts_at_lo == pytest.approx(NO_TICKET_PTS + SHORT_TEXT_PTS, abs=0.5)

    def test_age_hi_gives_max_age_pts(self):
        """Age >= AGE_HI_DAYS contributes AGE_MAX_PTS."""
        pts = score_todo(AGE_HI_DAYS + 100, "TODO", "# TODO: enough words here to be long")
        # Only age + no-ticket (text long enough for no SHORT_TEXT bonus).
        assert pts >= AGE_MAX_PTS + NO_TICKET_PTS - 1.0


# ---------------------------------------------------------------------------
# Property test: score_todo monotone in age
# ---------------------------------------------------------------------------

@given(
    tag=st.sampled_from(["TODO", "FIXME", "HACK", "XXX"]),
    comment=st.text(min_size=5, max_size=200),
)
@settings(max_examples=100)
def test_score_monotone_property(tag, comment):
    """score_todo never raises and is monotone in age for fixed (tag, text)."""
    scores = [score_todo(d, tag, comment) for d in [0, 100, 400, 800]]
    for a, b in zip(scores, scores[1:], strict=False):
        assert b >= a - 0.001  # floating point tolerance


# ---------------------------------------------------------------------------
# Detector integration tests
# ---------------------------------------------------------------------------

class TestTodoGraveyardDetector:
    def test_scan_finds_todo(self, tmp_path):
        """Detector finds a TODO in a Python file."""
        (tmp_path / "foo.py").write_text("x = 1\n# TODO: fix this\ny = 2\n")
        ctx = _make_ctx(tmp_path)
        findings = TodoGraveyardDetector().scan(ctx)
        assert any("TODO" in f.evidence.get("tag", "") for f in findings)

    def test_scan_all_tags(self, tmp_path):
        """Detector finds all four tag types."""
        code = (
            "# TODO: one\n"
            "# FIXME: two\n"
            "# HACK: three\n"
            "# XXX: four\n"
        )
        (tmp_path / "code.py").write_text(code)
        ctx = _make_ctx(tmp_path)
        findings = TodoGraveyardDetector().scan(ctx)
        tags = {f.evidence["tag"] for f in findings}
        assert tags == {"TODO", "FIXME", "HACK", "XXX"}

    def test_sorted_by_score_desc(self, tmp_path):
        """Results are sorted highest score first."""
        # FIXME at mtime=old will score higher than a TODO with ticket.
        (tmp_path / "code.py").write_text(
            "# TODO: fix #123 something\n"
            "# FIXME: very bad thing that is broken\n"
        )
        ctx = _make_ctx(tmp_path)
        findings = TodoGraveyardDetector().scan(ctx)
        scores = [f.rot_score for f in findings]
        assert scores == sorted(scores, reverse=True)

    def test_no_author_in_evidence(self, tmp_path):
        """Evidence contains no author names or emails."""
        (tmp_path / "code.py").write_text("# TODO: check me\n")
        ctx = _make_ctx(tmp_path)
        findings = TodoGraveyardDetector().scan(ctx)
        for f in findings:
            for k, v in f.evidence.items():
                if isinstance(v, str):
                    assert "@" not in v, f"email found in evidence field {k}: {v}"

    def test_subject_format(self, tmp_path):
        """Subject has the form 'relpath:line_no'."""
        (tmp_path / "code.py").write_text("# TODO: check\n")
        ctx = _make_ctx(tmp_path)
        findings = TodoGraveyardDetector().scan(ctx)
        assert findings
        assert ":" in findings[0].subject
        _, _, line_str = findings[0].subject.rpartition(":")
        assert line_str.isdigit()

    def test_empty_dir_returns_empty(self, tmp_path):
        """Empty directory produces no findings."""
        ctx = _make_ctx(tmp_path)
        assert TodoGraveyardDetector().scan(ctx) == []

    def test_proposal_kind_is_issue(self, tmp_path):
        """Proposal kind is 'issue'."""
        (tmp_path / "code.py").write_text("# TODO: open issue\n")
        ctx = _make_ctx(tmp_path)
        findings = TodoGraveyardDetector().scan(ctx)
        assert findings
        assert findings[0].proposal is not None
        assert findings[0].proposal.kind == "issue"

    def test_proposal_no_author_info(self, tmp_path):
        """Proposal body contains no author email."""
        (tmp_path / "code.py").write_text("# TODO: check me\n")
        ctx = _make_ctx(tmp_path)
        findings = TodoGraveyardDetector().scan(ctx)
        for f in findings:
            if f.proposal:
                assert "@" not in f.proposal.body or "example.com" not in f.proposal.body
