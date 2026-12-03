"""Necropip detector: scans Python dependencies."""

from __future__ import annotations

import json
from pathlib import Path

from necropip.parse import canonicalize_name, parse_requirements_file
from necropip.scoring_weights import (
    INACTIVE_PTS,
    MAJORS_BEHIND_MAX_PTS,
    MAJORS_BEHIND_PER,
    MONTHS_SINCE_HI,
    MONTHS_SINCE_LO,
    MONTHS_SINCE_MAX_PTS,
    REPLACEMENT_ABANDONED_PTS,
    REPLACEMENT_RENAMED_PTS,
    REPLACEMENT_STDLIB_PTS,
    YANKED_PTS,
)
from necropip.sources import fetch_pypi
from rotkit.models import ActionProposal, Finding, ScanContext
from rotkit.registry import register
from rotkit.scoring import clamp_score, severity_for


def _load_replacements() -> dict:
    """Load replacements.json.

    Returns empty dict if file doesn't exist or can't be parsed.
    """
    # Determine path relative to this module.
    module_dir = Path(__file__).parent.parent.parent
    replacements_file = module_dir / "data" / "replacements.json"

    try:
        if replacements_file.exists():
            with open(replacements_file) as f:
                data = json.load(f)
                return data.get("replacements", {})
    except (OSError, ValueError, AttributeError):
        # Missing or malformed data is not fatal: the detector works without
        # curated replacements, so degrade to an empty table.
        return {}

    return {}


def _ramp(x: float, lo: float, hi: float, max_pts: float) -> float:
    """Linear ramp (copy of Rotkit's ramp for convenience)."""
    if x < lo:
        return 0.0
    if x >= hi:
        return max_pts
    return (x - lo) / (hi - lo) * max_pts


def _score_package(
    name: str, specifier: str, pinned_version: str | None, http, replacements: dict
) -> tuple[float, dict]:
    """Score a single package.

    Args:
        name: Canonical package name.
        specifier: Version specifier.
        pinned_version: Exact pinned version or None.
        http: HTTP client.
        replacements: Replacements dict.

    Returns:
        (score, evidence dict)
    """
    score = 0.0
    evidence = {}

    # Fetch PyPI data.
    pypi_info = fetch_pypi(http, name, pinned_version)
    evidence["lookup"] = "success"

    # Score: months since release.
    if pypi_info.months_since_release is not None:
        months_pts = _ramp(
            pypi_info.months_since_release,
            MONTHS_SINCE_LO,
            MONTHS_SINCE_HI,
            MONTHS_SINCE_MAX_PTS,
        )
        score += months_pts
        evidence["months_since_release"] = pypi_info.months_since_release
        evidence["months_pts"] = round(months_pts, 1)

    # Score: inactive classifier.
    if pypi_info.is_inactive:
        score += INACTIVE_PTS
        evidence["is_inactive"] = True

    # Score: yanked version.
    if pypi_info.is_yanked:
        score += YANKED_PTS
        evidence["is_yanked"] = True

    # Score: major versions behind.
    if pypi_info.latest_version and pinned_version:
        try:
            # Simple heuristic: count leading digits.
            pinned_major = int(pinned_version.split(".")[0])
            latest_major = int(pypi_info.latest_version.split(".")[0])
            majors_behind = max(0, latest_major - pinned_major)
            majors_pts = min(MAJORS_BEHIND_MAX_PTS, majors_behind * MAJORS_BEHIND_PER)
            score += majors_pts
            evidence["majors_behind"] = majors_behind
            evidence["majors_pts"] = round(majors_pts, 1)
        except (ValueError, IndexError):
            pass

    # Score: curated replacements.
    canonical_name = canonicalize_name(name)
    if canonical_name in replacements:
        repl = replacements[canonical_name]
        kind = repl.get("kind", "")
        if kind == "abandoned":
            score += REPLACEMENT_ABANDONED_PTS
            evidence["replacement_kind"] = "abandoned"
        elif kind == "renamed":
            score += REPLACEMENT_RENAMED_PTS
            evidence["replacement_kind"] = "renamed"
        elif kind == "stdlib":
            score += REPLACEMENT_STDLIB_PTS
            evidence["replacement_kind"] = "stdlib"

    return score, evidence


@register
class NecropipDetector:
    """Python dependency scanner."""

    name = "necropip"

    def scan(self, ctx: ScanContext):
        """Scan for dead/abandoned/vulnerable Python dependencies.

        Args:
            ctx: Scan context.

        Yields:
            Findings for each dependency.
        """
        findings = []

        # Load replacements.
        replacements = _load_replacements()

        # Find requirements files in root.
        req_files = []
        for pattern in ["*requirements*.txt", "pyproject.toml"]:
            req_files.extend(ctx.root.glob(pattern))

        # Parse all requirements.
        all_deps = {}
        warnings = []

        for req_file in req_files:
            if req_file.name == "pyproject.toml":
                # TODO: Parse pyproject.toml [project.dependencies]
                pass
            else:
                deps, warns = parse_requirements_file(req_file)
                warnings.extend(warns)
                for dep in deps:
                    all_deps[dep.name] = dep

        # Score each dependency.
        for name, dep in sorted(all_deps.items()):
            score_val, evidence = _score_package(
                name, dep.specifier, dep.pinned_version, ctx.http, replacements
            )
            clamped_score = clamp_score(score_val)
            severity = severity_for(clamped_score)

            # Determine proposal.
            repl_entry = replacements.get(name, {})
            if repl_entry.get("kind") == "abandoned":
                proposal_kind = "replace"
                proposal_text = f"`{name}` is abandoned. Recommended replacement: `{repl_entry.get('replacement', '?')}`. Reason: {repl_entry.get('note', '')}."
            elif repl_entry.get("kind") == "renamed":
                proposal_kind = "replace"
                proposal_text = f"`{name}` has been renamed to `{repl_entry.get('replacement', '?')}`. Update your requirements."
            elif repl_entry.get("kind") == "stdlib":
                proposal_kind = "review"
                proposal_text = f"`{name}` is now in the Python standard library as `{repl_entry.get('replacement', '?')}`. Consider upgrading."
            else:
                if clamped_score >= 50:
                    proposal_kind = "upgrade"
                    latest = evidence.get("latest_version", "?")
                    proposal_text = f"Upgrade `{name}` from {dep.pinned_version or 'any'} to {latest} or later."
                else:
                    proposal_kind = "review"
                    proposal_text = f"Review `{name}`: {clamped_score}/100 rot score. Last release {evidence.get('months_since_release', '?')} months ago."

            proposal = ActionProposal(
                kind=proposal_kind,
                summary=f"{name}: {severity.upper()}",
                body=proposal_text,
            )

            finding = Finding(
                detector=self.name,
                subject=name,
                title=f"Python package: {name}",
                detail=f"Version: {dep.specifier or 'any'}{' (pinned: ' + dep.pinned_version + ')' if dep.pinned_version else ''}",
                rot_score=clamped_score,
                severity=severity,
                evidence={k: v for k, v in evidence.items() if not isinstance(v, float)},
                proposal=proposal,
            )
            findings.append(finding)

        return findings
