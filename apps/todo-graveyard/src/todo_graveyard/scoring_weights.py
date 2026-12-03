"""Scoring weights for todo-graveyard."""

from __future__ import annotations

from rotkit.scoring import ramp

# Age: ramp 0 pts (<=1 month / 30 days) to 60 pts (>=24 months / 730 days).
AGE_LO_DAYS = 30
AGE_HI_DAYS = 730
AGE_MAX_PTS = 60.0

# Tag bonus points (additive).
TAG_BONUS: dict[str, float] = {
    "FIXME": 15.0,
    "HACK":  15.0,
    "XXX":   10.0,
    "TODO":   0.0,
}

# No ticket reference (#123, ABC-123, or URL) in the comment text.
NO_TICKET_PTS = 10.0

# Very short comment text (fewer than 8 non-whitespace characters after the tag).
SHORT_TEXT_PTS = 5.0

# Ticket patterns: GitHub/Jira issue reference or bare URL.
import re  # noqa: E402  (placed after constants for readability)

_TICKET_RE = re.compile(
    r"#\d+"                    # GitHub issue: #123
    r"|[A-Z]{2,}-\d+"          # Jira-style: ABC-123
    r"|https?://"              # any URL
)


def score_todo(age_days: int, tag: str, comment_text: str) -> float:
    """Compute rot score for a single TODO comment.

    Args:
        age_days: Days since the line was last committed (or mtime age).
        tag: Comment tag in uppercase: TODO, FIXME, HACK, XXX.
        comment_text: Full text of the comment line (stripped).

    Returns:
        Raw (un-clamped) score.
    """
    pts = ramp(age_days, AGE_LO_DAYS, AGE_HI_DAYS, AGE_MAX_PTS)
    pts += TAG_BONUS.get(tag.upper(), 0.0)

    # No ticket reference.
    if not _TICKET_RE.search(comment_text):
        pts += NO_TICKET_PTS

    # Text length after tag: strip the tag and surrounding punctuation.
    after_tag = re.sub(rf".*?\b{re.escape(tag)}\b[:\s]*", "", comment_text, count=1, flags=re.IGNORECASE)
    if len(after_tag.strip()) < 8:
        pts += SHORT_TEXT_PTS

    return pts
