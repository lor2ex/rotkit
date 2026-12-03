"""Example detector: finds files named old_*."""

from __future__ import annotations

from rotkit.models import Finding, ScanContext
from rotkit.registry import register
from rotkit.safe_io import iter_text_files
from rotkit.scoring import clamp_score, severity_for


@register
class ExampleDetector:
    """Example detector that flags files named old_*."""

    name = "example"

    def scan(self, ctx: ScanContext) -> list[Finding]:
        """Find all files named old_*.

        Args:
            ctx: Scan context.

        Returns:
            Findings for each old_* file.
        """
        findings = []
        for f in iter_text_files(ctx.root):
            if f.name.startswith("old_"):
                score = clamp_score(50)
                severity = severity_for(score)
                finding = Finding(
                    detector=self.name,
                    subject=str(f.relative_to(ctx.root)),
                    title=f"File named {f.name}",
                    detail=f"Found file with 'old_' prefix: {f.relative_to(ctx.root)}",
                    rot_score=score,
                    severity=severity,
                    evidence={"filename": f.name},
                )
                findings.append(finding)
        return findings