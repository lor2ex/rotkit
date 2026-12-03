"""Tests for rotkit.models."""

from __future__ import annotations

from hypothesis import given, settings
from hypothesis import strategies as st

from rotkit.models import Finding, make_id


class TestFindingId:
    """Tests for Finding.id stability."""

    def test_make_id_stable(self) -> None:
        """Same detector+subject always gives same id."""
        id1 = make_id("detector1", "subject1")
        id2 = make_id("detector1", "subject1")
        assert id1 == id2
        assert len(id1) == 12

    def test_make_id_different_detector(self) -> None:
        """Different detector gives different id."""
        id1 = make_id("detector1", "subject1")
        id2 = make_id("detector2", "subject1")
        assert id1 != id2

    def test_make_id_different_subject(self) -> None:
        """Different subject gives different id."""
        id1 = make_id("detector1", "subject1")
        id2 = make_id("detector1", "subject2")
        assert id1 != id2

    @given(detector=st.text(), subject=st.text())
    @settings(max_examples=100)
    def test_prop_make_id_stable(self, detector: str, subject: str) -> None:
        """P4: make_id is stable for any detector+subject."""
        id1 = make_id(detector, subject)
        id2 = make_id(detector, subject)
        assert id1 == id2
        assert len(id1) == 12
        assert all(c in "0123456789abcdef" for c in id1)


class TestFinding:
    """Tests for Finding model."""

    def test_finding_creation_valid(self) -> None:
        """Creating a valid finding works."""
        f = Finding(
            detector="test",
            subject="thing",
            title="A title",
            detail="Details",
            rot_score=50,
            severity="aging",
        )
        assert f.detector == "test"
        assert f.rot_score == 50
        assert f.severity == "aging"

    def test_finding_with_id(self) -> None:
        """Finding.with_id creates finding with stable id."""
        f1 = Finding.with_id(detector="test", subject="thing", title="Title", rot_score=50, severity="aging")
        f2 = Finding.with_id(detector="test", subject="thing", title="Title", rot_score=50, severity="aging")
        assert f1.id == f2.id
        assert f1.id == make_id("test", "thing")

    def test_finding_invalid_score_negative(self) -> None:
        """Creating finding with negative score raises ValueError."""
        try:
            Finding(detector="test", subject="thing", rot_score=-1, severity="fresh")
            raise AssertionError("Should have raised")
        except ValueError as e:
            assert "rot_score" in str(e)

    def test_finding_invalid_score_over_100(self) -> None:
        """Creating finding with score > 100 raises ValueError."""
        try:
            Finding(detector="test", subject="thing", rot_score=101, severity="fresh")
            raise AssertionError("Should have raised")
        except ValueError as e:
            assert "rot_score" in str(e)

    def test_finding_invalid_severity(self) -> None:
        """Creating finding with invalid severity raises ValueError."""
        try:
            Finding(detector="test", subject="thing", rot_score=50, severity="invalid")
            raise AssertionError("Should have raised")
        except ValueError as e:
            assert "severity" in str(e)

    def test_finding_valid_scores(self) -> None:
        """Finding accepts any score in [0, 100]."""
        for score in [0, 1, 50, 99, 100]:
            f = Finding(detector="test", subject="thing", rot_score=score, severity="fresh")
            assert f.rot_score == score

    @given(score=st.integers(min_value=0, max_value=100))
    @settings(max_examples=100)
    def test_prop_finding_score_range(self, score: int) -> None:
        """P1: Finding accepts any score in [0, 100]."""
        f = Finding(detector="test", subject="thing", rot_score=score, severity="fresh")
        assert f.rot_score == score
        assert 0 <= f.rot_score <= 100

    def test_finding_frozen(self) -> None:
        """Finding is frozen (immutable)."""
        f = Finding(detector="test", subject="thing", rot_score=50, severity="aging")
        try:
            f.rot_score = 60  # type: ignore
            raise AssertionError("Should have raised")
        except (AttributeError, ValueError):
            pass
