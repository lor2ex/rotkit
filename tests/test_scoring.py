"""Tests for rotkit.scoring."""

from __future__ import annotations

from hypothesis import given, settings
from hypothesis import strategies as st

from rotkit.scoring import clamp_score, ramp, severity_for


class TestRamp:
    """Tests for ramp function."""

    def test_ramp_below_lo(self) -> None:
        """Ramp is 0 below lo."""
        assert ramp(0, 10, 20, 100) == 0
        assert ramp(5, 10, 20, 100) == 0

    def test_ramp_above_hi(self) -> None:
        """Ramp is max_pts above hi."""
        assert ramp(20, 10, 20, 100) == 100
        assert ramp(100, 10, 20, 100) == 100

    def test_ramp_linear(self) -> None:
        """Ramp is linear between lo and hi."""
        assert ramp(15, 10, 20, 100) == 50  # Midpoint

    @given(x=st.floats(allow_nan=False, allow_infinity=False), lo=st.floats(allow_nan=False, allow_infinity=False), hi=st.floats(allow_nan=False, allow_infinity=False), max_pts=st.floats(min_value=0, max_value=1000, allow_nan=False, allow_infinity=False))
    @settings(max_examples=100, deadline=None)
    def test_prop_ramp_monotonic(self, x: float, lo: float, hi: float, max_pts: float) -> None:
        """P2: ramp is monotonic non-decreasing in x."""
        if lo >= hi:
            lo, hi = min(lo, hi), max(lo, hi)
        if lo == hi:
            hi = lo + 1

        x1 = x
        x2 = x + 1

        y1 = ramp(x1, lo, hi, max_pts)
        y2 = ramp(x2, lo, hi, max_pts)
        assert y2 >= y1

    @given(x=st.floats(allow_nan=False, allow_infinity=False), lo=st.floats(allow_nan=False, allow_infinity=False), hi=st.floats(allow_nan=False, allow_infinity=False), max_pts=st.floats(min_value=0, max_value=1000, allow_nan=False, allow_infinity=False))
    @settings(max_examples=100, deadline=None)
    def test_prop_ramp_bounded(self, x: float, lo: float, hi: float, max_pts: float) -> None:
        """Ramp result is always in [0, max_pts]."""
        if lo >= hi:
            lo, hi = min(lo, hi), max(lo, hi)
        if lo == hi:
            hi = lo + 1

        result = ramp(x, lo, hi, max_pts)
        assert 0 <= result <= max_pts


class TestClampScore:
    """Tests for clamp_score function."""

    def test_clamp_score_valid(self) -> None:
        """Valid scores pass through."""
        assert clamp_score(0) == 0
        assert clamp_score(50) == 50
        assert clamp_score(100) == 100

    def test_clamp_score_negative(self) -> None:
        """Negative scores clamp to 0."""
        assert clamp_score(-100) == 0
        assert clamp_score(-1) == 0

    def test_clamp_score_over_100(self) -> None:
        """Scores > 100 clamp to 100."""
        assert clamp_score(101) == 100
        assert clamp_score(1000) == 100

    def test_clamp_score_rounding(self) -> None:
        """Scores are rounded to int."""
        assert clamp_score(50.5) == 50 or clamp_score(50.5) == 51  # Banker's rounding

    @given(x=st.floats(allow_nan=False, allow_infinity=False))
    @settings(max_examples=100, deadline=None)
    def test_prop_clamp_score_range(self, x: float) -> None:
        """P1: clamp_score always returns int in [0, 100]."""
        result = clamp_score(x)
        assert isinstance(result, int)
        assert 0 <= result <= 100


class TestSeverityFor:
    """Tests for severity_for function."""

    def test_severity_fresh(self) -> None:
        """Scores 0-24 are fresh."""
        assert severity_for(0) == "fresh"
        assert severity_for(10) == "fresh"
        assert severity_for(24) == "fresh"

    def test_severity_aging(self) -> None:
        """Scores 25-49 are aging."""
        assert severity_for(25) == "aging"
        assert severity_for(37) == "aging"
        assert severity_for(49) == "aging"

    def test_severity_decaying(self) -> None:
        """Scores 50-74 are decaying."""
        assert severity_for(50) == "decaying"
        assert severity_for(62) == "decaying"
        assert severity_for(74) == "decaying"

    def test_severity_dead(self) -> None:
        """Scores 75-100 are dead."""
        assert severity_for(75) == "dead"
        assert severity_for(87) == "dead"
        assert severity_for(100) == "dead"

    @given(score=st.integers(min_value=0, max_value=100))
    @settings(max_examples=100)
    def test_prop_severity_valid(self, score: int) -> None:
        """P3: severity_for returns valid severity for any score in [0, 100]."""
        sev = severity_for(score)
        assert sev in ("fresh", "aging", "decaying", "dead")

    @given(s1=st.integers(min_value=0, max_value=99), s2=st.integers(min_value=1, max_value=100))
    @settings(max_examples=100)
    def test_prop_severity_monotonic(self, s1: int, s2: int) -> None:
        """P3: Higher score never gives 'fresher' severity."""
        if s1 < s2:
            sev1 = severity_for(s1)
            sev2 = severity_for(s2)
            order = ["fresh", "aging", "decaying", "dead"]
            assert order.index(sev1) <= order.index(sev2)
