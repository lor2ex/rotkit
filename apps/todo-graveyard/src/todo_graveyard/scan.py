"""scan.py: find TODO/FIXME/HACK/XXX markers in source text."""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass

logger = logging.getLogger(__name__)

# Maximum matches before truncation warning.
MAX_MATCHES = 5_000

# Tags recognised.
TAGS = frozenset({"TODO", "FIXME", "HACK", "XXX"})

# Comment-marker prefix pattern.  Matches the comment character(s) then
# optional whitespace, then the tag.  Uses a non-capturing group so the outer
# group captures only the tag itself.
#
# Supported markers: # // /* * -- <!-- ;
#   - `*` alone covers both C-style block-comment continuation lines and JSDoc.
#   - `<!--` covers HTML comments.
_COMMENT_PREFIX = r"(?:#|//|/\*|\*|--|<!--|;)\s*"
_TAG_GROUP = r"(TODO|FIXME|HACK|XXX)"
_AFTER_TAG = r"(?:[:\s]|$)"  # colon, whitespace, or end-of-line after tag

# Compile once: search (not match) so it finds the pattern anywhere on a line.
_PATTERN = re.compile(rf"{_COMMENT_PREFIX}{_TAG_GROUP}{_AFTER_TAG}", re.IGNORECASE)


@dataclass(frozen=True)
class Match:
    """A single TODO-family comment found in a file."""

    line_no: int   # 1-based line number
    tag: str       # Uppercase tag: TODO, FIXME, HACK, XXX
    text: str      # Full text of the matching line (stripped)


def find_todos(text: str) -> list[Match]:
    """Find TODO/FIXME/HACK/XXX markers in *text*.

    Only matches markers that follow a recognised comment character
    (#, //, /*, *, --, <!--, ;).

    Args:
        text: Source text to scan.

    Returns:
        List of Match objects in line order.  Truncated to MAX_MATCHES with a
        warning if more would be found.
    """
    results: list[Match] = []
    truncated = False

    for line_no, line in enumerate(text.splitlines(), start=1):
        m = _PATTERN.search(line)
        if m is None:
            continue

        tag = m.group(1).upper()
        if tag not in TAGS:
            continue  # belt-and-suspenders guard

        results.append(Match(line_no=line_no, tag=tag, text=line.strip()))

        if len(results) >= MAX_MATCHES:
            truncated = True
            break

    if truncated:
        logger.warning(
            "find_todos: truncated at %d matches; file may contain many more.", MAX_MATCHES
        )

    return results
