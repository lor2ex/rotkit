"""Reporters for text, JSON, and HTML output."""

from __future__ import annotations

import string


def sanitize(text: str, limit: int = 500) -> str:
    """Sanitize untrusted string.

    Args:
        text: Input text.
        limit: Max length.

    Returns:
        Sanitized text with control characters removed and length limited.
    """
    # Remove control characters (keep printable ASCII and common Unicode).
    # string.printable also contains the C0 controls \x0b and \x0c; drop
    # them so only tab, LF and CR survive (property P7).
    allowed_chars = (set(string.printable) | {chr(i) for i in range(0x80, 0x100)}) - {
        "\x0b",
        "\x0c",
    }
    text = "".join(c for c in text if c in allowed_chars or ord(c) >= 0x100)

    # Limit length.
    if len(text) > limit:
        text = text[:limit] + "..."

    return text
