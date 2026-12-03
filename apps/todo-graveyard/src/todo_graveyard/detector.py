"""detector.py: TodoGraveyardDetector registered with rotkit."""

from __future__ import annotations

import logging
import re

from rotkit.models import ActionProposal, Finding, ScanContext
from rotkit.registry import register
from rotkit.scoring import clamp_score, severity_for
from todo_graveyard.blame import line_ages
from todo_graveyard.discovery import find_files
from todo_graveyard.scan import find_todos
from todo_graveyard.scoring_weights import score_todo

logger = logging.getLogger(__name__)

# Regex used to detect ticket references in a comment line.
_TICKET_RE = re.compile(
    r"#\d+|[A-Z]{2,}-\d+|https?://",
    re.IGNORECASE,
)


def _sanitize(text: str, max_len: int = 120) -> str:
    """Truncate text to max_len and strip trailing whitespace."""
    return text[:max_len].rstrip()


@register
class TodoGraveyardDetector:
    """Detector for stale TODO/FIXME/HACK/XXX comments."""

    name = "todo-graveyard"

    def scan(self, ctx: ScanContext) -> list[Finding]:
        """Scan *ctx.root* for stale TODO-family comments.

        Args:
            ctx: Scan context (root, clock, http, options).

        Returns:
            List of Findings sorted by score desc, then path, then line.
        """
        now = ctx.clock()
        findings: list[Finding] = []

        for abs_path in find_files(ctx.root):
            try:
                rel = abs_path.relative_to(ctx.root)
                relpath = rel.as_posix()
                text = abs_path.read_text(encoding="utf-8", errors="replace")
            except OSError as exc:
                logger.debug("skip %s: %s", abs_path, exc)
                continue

            matches = find_todos(text)
            if not matches:
                continue

            line_numbers = [m.line_no for m in matches]
            ages = line_ages(ctx.root, relpath, line_numbers, now)

            for m in matches:
                age_days, age_source = ages.get(m.line_no, (0, "mtime"))
                has_ticket = bool(_TICKET_RE.search(m.text))

                raw_score = score_todo(age_days, m.tag, m.text)
                rot_score = clamp_score(raw_score)
                severity = severity_for(rot_score)

                subject = f"{relpath}:{m.line_no}"
                title = _sanitize(m.text)

                # Draft issue proposal (text only, no author info).
                draft_title = f"Stale {m.tag} at {subject}"
                draft_body = (
                    f"**Comment:** `{title}`\n\n"
                    f"**Age:** {age_days} days (source: {age_source})\n"
                    f"**Tag:** {m.tag}\n"
                    f"**Rot score:** {rot_score}/100\n\n"
                    "Resolve, link a ticket, or remove this comment."
                )

                proposal = ActionProposal(
                    kind="issue",
                    summary=_sanitize(draft_title, 120),
                    body=draft_body,
                )

                finding = Finding.with_id(
                    detector=self.name,
                    subject=subject,
                    title=_sanitize(title),
                    detail=m.text,
                    rot_score=rot_score,
                    severity=severity,
                    evidence={
                        "tag": m.tag,
                        "age_days": age_days,
                        "age_source": age_source,
                        "has_ticket": has_ticket,
                    },
                    proposal=proposal,
                )
                findings.append(finding)

        # Deterministic order: score desc, then path, then line number.
        findings.sort(
            key=lambda f: (
                -f.rot_score,
                *_subject_sort_key(f.subject),
            )
        )
        return findings


def _subject_sort_key(subject: str) -> tuple[str, int]:
    """Split 'path:line' into (path, line_int) for stable sorting."""
    if ":" in subject:
        path, _, line_str = subject.rpartition(":")
        try:
            return path, int(line_str)
        except ValueError:
            pass
    return subject, 0
