"""Text reporter: terminal output."""

from __future__ import annotations

from rotkit.models import ScanResult
from rotkit.reporters import sanitize


def render_text(result: ScanResult, tool_version: str = "0.1.0") -> str:
    """Render findings as text.

    Args:
        result: Scan result.
        tool_version: Tool version string.

    Returns:
        Text report.
    """
    lines = []
    lines.append(f"Rotkit v{tool_version} - Scan Results")
    lines.append("=" * 60)

    if result.errors:
        lines.append(f"\nErrors ({len(result.errors)}):")
        for err in result.errors:
            lines.append(f"  {err.get('detector', '?')}: {err.get('message', 'unknown error')}")

    if not result.findings:
        lines.append("\nNo findings.")
    else:
        lines.append(f"\nFindings ({len(result.findings)}):")
        for finding in sorted(result.findings, key=lambda f: (-f.rot_score, f.id)):
            lines.append(f"\n  [{finding.severity.upper()}] {sanitize(finding.title)}")
            lines.append(f"  Subject: {sanitize(finding.subject)}")
            lines.append(f"  Score: {finding.rot_score}/100")
            if finding.detail:
                lines.append(f"  Detail: {sanitize(finding.detail)}")
            if finding.evidence:
                lines.append("  Evidence:")
                for key, val in finding.evidence.items():
                    lines.append(f"    {key}: {sanitize(str(val))}")

    return "\n".join(lines)
