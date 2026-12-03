"""JSON reporter."""

from __future__ import annotations

import json
from datetime import datetime

from rotkit.models import ScanResult


def render_json(result: ScanResult, generated_at: datetime, tool_version: str = "0.1.0") -> str:
    """Render findings as JSON.

    Args:
        result: Scan result.
        generated_at: Generation timestamp.
        tool_version: Tool version string.

    Returns:
        JSON string.
    """
    # Build summary counts.
    summary = {"fresh": 0, "aging": 0, "decaying": 0, "dead": 0}
    for finding in result.findings:
        summary[finding.severity] += 1

    # Sort findings by score descending, then id ascending.
    sorted_findings = sorted(result.findings, key=lambda f: (-f.rot_score, f.id))

    # Serialize findings to dict.
    findings_data = []
    for f in sorted_findings:
        evidence = {k: v for k, v in f.evidence.items()}
        findings_data.append(
            {
                "schema_version": f.schema_version,
                "id": f.id,
                "detector": f.detector,
                "subject": f.subject,
                "title": f.title,
                "detail": f.detail,
                "rot_score": f.rot_score,
                "severity": f.severity,
                "evidence": evidence,
                "proposal": {
                    "kind": f.proposal.kind,
                    "summary": f.proposal.summary,
                    "body": f.proposal.body,
                }
                if f.proposal
                else None,
            }
        )

    # Build error data.
    errors_data = []
    for err in result.errors:
        errors_data.append({"detector": err.get("detector", "?"), "message": err.get("message", "")})

    # Build report dict.
    report = {
        "schema_version": "1.0",
        "tool_version": tool_version,
        "generated_at": generated_at.isoformat(),
        "summary": summary,
        "errors": errors_data,
        "findings": findings_data,
    }

    return json.dumps(report, indent=2, ensure_ascii=False)
