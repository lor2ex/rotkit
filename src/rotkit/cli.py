"""CLI: command-line interface."""

from __future__ import annotations

import argparse
import json
import sys
from datetime import UTC, datetime
from pathlib import Path

from rotkit.models import ScanContext, ScanResult
from rotkit.registry import all_detectors, discover, discovery_errors, get
from rotkit.reporters.html import render_html
from rotkit.reporters.json_ import render_json
from rotkit.reporters.text import render_text
from rotkit.safe_io import RealHttp


def _load_previous_scan(path: str) -> dict | None:
    """Load a previous JSON scan result."""
    try:
        return json.loads(Path(path).read_text())
    except Exception:
        return None


def _compare_findings(previous: dict | None, current: ScanResult) -> ScanResult:
    """Mark findings as new or unchanged, and list resolved ids."""
    if not previous:
        return current

    prev_ids = {f["id"] for f in previous.get("findings", [])}
    curr_ids = {f.id for f in current.findings}

    # Mark findings as new or unchanged.
    for finding in current.findings:
        if finding.id in prev_ids:
            # TODO: Add "unchanged" marker to finding (requires model change).
            pass

    # Findings not in current are resolved.
    # TODO: report resolved ids once Finding can carry an "unchanged" marker.
    _resolved = prev_ids - curr_ids

    return current


def main(argv: list[str] | None = None) -> int:
    """Main CLI entry point.

    Exit codes:
        0: OK (no findings >= --fail-on)
        1: At least one finding >= --fail-on
        2: Usage error
        3: Detector error
    """
    parser = argparse.ArgumentParser(
        prog="rotkit",
        description="Rot detection framework.",
    )

    subparsers = parser.add_subparsers(dest="command", help="Command")

    # Scan command
    scan_parser = subparsers.add_parser("scan", help="Scan for rot")
    scan_parser.add_argument("detector", help="Detector name")
    scan_parser.add_argument("path", nargs="?", default=".", help="Path to scan (default: .)")
    scan_parser.add_argument("--format", choices=["text", "json", "html"], default="text", help="Output format")
    scan_parser.add_argument("--out", help="Output file (default: stdout)")
    scan_parser.add_argument("--fail-on", choices=["fresh", "aging", "decaying", "dead"], default="fresh", help="Fail threshold")
    scan_parser.add_argument("--now", help="ISO8601 timestamp (for testing)")
    scan_parser.add_argument("--diff", help="Previous JSON scan for comparison")

    # List command
    subparsers.add_parser("list", help="List detectors")

    # Propose command
    propose_parser = subparsers.add_parser("propose", help="Draft proposals")
    propose_parser.add_argument("--out-dir", required=True, help="Output directory for proposals")

    args = parser.parse_args(argv)

    if args.command == "list":
        discover()
        for _err in discovery_errors():
            print(f"warning: detector import failed: {_err}", file=sys.stderr)
        detectors = all_detectors()
        if not detectors:
            print("No detectors registered.")
            return 0
        for name in sorted(detectors.keys()):
            print(f"  {name}")
        return 0

    if args.command == "propose":
        # TODO: Implement proposal generation.
        print("Proposal generation not yet implemented.")
        return 0

    if args.command == "scan":
        # Discover detectors.
        discover()

        # Get detector.
        try:
            detector_cls = get(args.detector)
        except KeyError:
            print(f"Error: unknown detector {args.detector!r}")
            for _err in discovery_errors():
                print(f"  import failed: {_err}", file=sys.stderr)
            return 2

        # Resolve scan root.
        scan_root = Path(args.path).resolve()
        if not scan_root.exists():
            print(f"Error: path does not exist: {args.path}")
            return 2

        # Set up context.
        if args.now:
            try:
                clock_time = datetime.fromisoformat(args.now)
            except ValueError:
                print(f"Error: invalid ISO8601 timestamp: {args.now}")
                return 2
        else:
            clock_time = datetime.now(UTC)

        def clock() -> datetime:
            return clock_time

        http = RealHttp()

        ctx = ScanContext(
            root=scan_root,
            clock=clock,
            http=http,
            options={},
        )

        # Run detector.
        result = ScanResult()
        try:
            detector = detector_cls()
            findings = detector.scan(ctx)
            if findings is None:
                findings = []
            result.findings.extend(findings)
        except Exception as e:
            result.errors.append({
                "detector": args.detector,
                "message": str(e),
            })
            http.close()
            print(f"Error: detector {args.detector!r} failed: {e}", file=sys.stderr)
            return 3

        http.close()

        # Compare with previous if --diff given.
        if args.diff:
            previous = _load_previous_scan(args.diff)
            result = _compare_findings(previous, result)

        # Render report.
        if args.format == "text":
            report = render_text(result)
        elif args.format == "json":
            report = render_json(result, clock_time)
        elif args.format == "html":
            report = render_html(result, clock_time)
        else:
            print(f"Error: unknown format {args.format!r}")
            return 2

        # Write output.
        if args.out:
            Path(args.out).parent.mkdir(parents=True, exist_ok=True)
            Path(args.out).write_text(report, encoding="utf-8")
            print(f"Report written to {args.out}")
        else:
            print(report)

        # Check exit code based on --fail-on.
        fail_threshold = {"fresh": 0, "aging": 25, "decaying": 50, "dead": 75}[args.fail_on]
        for finding in result.findings:
            if finding.rot_score >= fail_threshold:
                return 1

        return 0

    # No command specified.
    parser.print_help()
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
