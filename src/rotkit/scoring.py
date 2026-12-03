"""Scoring module: pure functions for rot scoring."""

from __future__ import annotations

# Scoring constants
FRESH_THRESHOLD = 0
AGING_THRESHOLD = 25
DECAYING_THRESHOLD = 50
DEAD_THRESHOLD = 75


def ramp(x: float, lo: float, hi: float, max_pts: float) -> float:
    """Linear ramp from (lo, 0) to (hi, max_pts), flat before and after.

    Args:
        x: Input value.
        lo: Lower threshold (value < lo gives 0).
        hi: Upper threshold (value >= hi gives max_pts).
        max_pts: Maximum points.

    Returns:
        Points in range [0, max_pts].
    """
    if x < lo:
        return 0.0
    if x >= hi:
        return max_pts
    return (x - lo) / (hi - lo) * max_pts


def clamp_score(x: float) -> int:
    """Clamp score to [0, 100] and round to int.

    Args:
        x: Raw score.

    Returns:
        Score in range [0, 100].
    """
    return max(0, min(100, round(x)))


def severity_for(score: int) -> str:
    """Derive severity from rot score.

    Args:
        score: Rot score in [0, 100].

    Returns:
        One of: fresh, aging, decaying, dead.
    """
    if score < AGING_THRESHOLD:
        return "fresh"
    if score < DECAYING_THRESHOLD:
        return "aging"
    if score < DEAD_THRESHOLD:
        return "decaying"
    return "dead"
