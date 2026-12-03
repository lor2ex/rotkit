"""HTML reporter: graveyard template."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, select_autoescape

from rotkit.models import ScanResult
from rotkit.reporters import sanitize


def render_html(result: ScanResult, generated_at: datetime, tool_version: str = "0.1.0") -> str:
    """Render findings as HTML using Jinja2.

    Args:
        result: Scan result.
        generated_at: Generation timestamp.
        tool_version: Tool version string.

    Returns:
        HTML string (sanitized, with CSP headers).
    """
    # Set up Jinja2 with autoescape ON.
    template_dir = Path(__file__).parent / "templates"
    env = Environment(
        loader=FileSystemLoader(str(template_dir)),
        autoescape=select_autoescape(enabled_extensions=("html",)),
        trim_blocks=True,
        lstrip_blocks=True,
    )

    template = env.get_template("graveyard.html.j2")

    # Build summary.
    summary = {"fresh": 0, "aging": 0, "decaying": 0, "dead": 0}
    for finding in result.findings:
        summary[finding.severity] += 1

    # Sort findings by score descending.
    sorted_findings = sorted(result.findings, key=lambda f: (-f.rot_score, f.id))

    # Render template with sanitize function available.
    html = template.render(
        generated_at=generated_at.isoformat(),
        tool_version=tool_version,
        summary=summary,
        findings=sorted_findings,
        errors=result.errors,
        sanitize=sanitize,  # Pass sanitize function to template
    )

    return html
