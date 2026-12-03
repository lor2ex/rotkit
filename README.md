# Rotkit

**Rotkit** is a tiny Python framework for building "rot detectors"—tools that find abandoned code, stale dependencies, and forgotten tasks. Plug in a detector, get a 0-100 rot score, a spooky-but-accessible "graveyard" HTML report, a CI gate, and a Kiro Crew schedule. No external APIs at runtime; all detection is deterministic code.

**Live demo:** [graveyard reports](https://lor2ex.github.io/rotkit/demo/index.html).

## Why Rotkit?

Code accumulates silent debt. Dependencies age. TODOs pile up. Rotkit detects these patterns and surfaces them as "tombstones"—findings sorted by severity (fresh → dead)—so you can see what needs attention. The skeleton is intentionally tiny: a detector is one Python file. Add scoring weights, run it on a codebase, get a report. That's it.

**Built with Kiro Crew** (specs, steering, hooks, property-based tests, scheduled jobs). See [How it was built](docs/KIRO_USAGE.md).

## 60-Second Quickstart

```bash
pip install -e . -e apps/necropip -e apps/todo-graveyard   # core + both apps
rotkit list                                                # example, necropip, todo-graveyard
rotkit scan necropip . --format html --out report.html
```

Open `report.html` in your browser. Each "tombstone" shows a finding: package name, rot score (0–100), why it matters, suggested action.

```bash
rotkit scan todo-graveyard . --format json | jq '.findings | length'  # Count stale TODOs
rotkit scan example . --fail-on decaying                             # Exit 1 if anything ≥50 pts
```

## Add a Detector in One File

A detector is a Python class with `name` and `scan(ctx)`. Here's the full example from `src/rotkit/detectors/example.py`:

```python
from rotkit.models import Finding, ScanContext
from rotkit.registry import register
from rotkit.scoring import clamp_score, severity_for
from rotkit.safe_io import iter_text_files

@register
class ExampleDetector:
    name = "example"

    def scan(self, ctx: ScanContext):
        """Find all files named old_*."""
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
```

**That's a full detector.** It scans files, scores them, yields findings. Rotkit handles: CLI, HTML templating, scoring, registry, caching, timeouts, network limits.

For installed apps, register the module in `pyproject.toml` so `rotkit list` discovers it:

```toml
[project.entry-points."rotkit.detectors"]
my_app = "my_app.detector"
```

Then `pip install -e .` and `rotkit scan my_app` works.

## Safety Model

Rotkit scans **untrusted code** in a **trusted environment**. Here's how we keep it safe:

- **Path confinement**: All paths resolved and confined to the scan root. Symlinks leaving the root are skipped.
- **Subprocess isolation**: Only `git` is ever executed, with argument lists (no shell).
- **Network safety**: HTTPS only, per-detector host allowlist, 10s timeout, 5 MB max response, 200 request cap, no cross-host redirects.
- **Output sanitization**: HTML generated with Jinja2 autoescape ON, CSP meta tag, no inline scripts, no external resources.
- **Detector isolation**: If one detector crashes, Rotkit records an error and continues with the next.
- **No secrets**: Repository contains no API keys. Scanning never modifies code.

[Full security policy](.kiro/steering/security.md).

## Detectors

| Detector | Purpose | Status |
|----------|---------|--------|
| example | Finds files named `old_*` (demo) | ✅ Core |
| necropip | Abandoned / outdated Python dependencies | ✅ App 1 |
| todo-graveyard | Stale TODO/FIXME/HACK/XXX comments | ✅ App 2 |

## Architecture

```
Rotkit
├── Models (Finding, ScanResult, ScanContext)
├── Registry (auto-discovery + entry points)
├── Detectors (run in isolation, errors caught)
├── Scoring (pure functions, weights in one place)
├── Safe IO (path confinement, http limits, git)
├── Reporters (text, JSON, HTML)
└── CLI (argparse, exit codes)

Apps
├── necropip (Python dependency scanner)
└── todo-graveyard (TODO/FIXME aging)
```

## Usage

### CLI

```bash
rotkit scan <detector> [PATH] [--format text|json|html] [--out FILE] \
  [--fail-on fresh|aging|decaying|dead] [--now ISO8601] [--diff PREVIOUS.json]

rotkit list              # Show detectors
rotkit propose --out-dir DIR  # Draft proposals
```

Exit codes: `0` no findings at/above the threshold; `1` at least one finding at/above it; `2` usage error; `3` detector error. The threshold defaults to `fresh` (0 points), so **any** finding exits 1 — pass `--fail-on decaying` (or `dead`) to relax the CI gate.

### In code

```python
from datetime import UTC, datetime
from pathlib import Path

from rotkit.models import ScanContext
from rotkit.registry import discover, get
from rotkit.safe_io import RealHttp

discover()  # load detectors from the package and entry points
detector = get("example")()  # the registry stores classes; instantiate one
ctx = ScanContext(
    root=Path("."),
    clock=lambda: datetime.now(UTC),
    http=RealHttp(allowlist=["example.com"]),
    options={},
)
findings = list(detector.scan(ctx))
```

### Crew

Schedule weekly scans in Kiro Crew. See `crew/README.md`.

## Reports

Rotkit generates three report formats:

1. **Text** - terminal-friendly, one finding per line
2. **JSON** - schema_version, findings sorted by score, metadata
3. **HTML** - self-contained "graveyard" page with dark theme, tombstone cards, CSP headers

All reports are deterministic (byte-identical for the same findings and clock).

## Known limitations

- `rotkit scan --diff` parses the previous report but does not yet mark findings as new/unchanged (needs a model change; tracked as spec-drift R5.4).
- `rotkit propose` is a stub.
- Necropip's OSV check returns 0 vulnerabilities: the OSV API needs POST and `RealHttp` is GET-only (tracked as spec-drift N2.2).
- Necropip's Streamlit UI (stretch task) is not implemented.

## Development

```bash
pip install -e ".[dev]"
python scripts/check.py all    # Lint, test, security
pytest tests/
ruff check src/
```

## License

MIT License. See [LICENSE](LICENSE) file.

## Built with Kiro

- **Specs**: three EARS requirement documents (rotkit-core, Necropip, TODO Graveyard) drove implementation task by task; every task maps to requirement IDs.
- **Steering**: five always-on files (product, tech, structure, security, testing) plus four manual commands: `/security-gate`, `/spec-drift`, `/usage-log`, `/demo-prep`.
- **Crew**: the specs were executed by a Kiro Crew agent (see `docs/KIRO_USAGE.md`); `crew/README.md` describes the weekly scan job and the morning brief.
- **Hooks**: four hook definitions ship in `.kiro/hooks/quality-hooks.json` (IDE-style: lint on save, secret scan, full gate after each task, auto-wire a new detector). The Crew runtime did not execute project hooks, so the same checks were run explicitly with `python scripts/check.py all`.
- **Property-based tests (Hypothesis)**: found two real bugs — HTML output kept the C0 control characters `\x0b`/`\x0c` (property P7), and `confine()` let a POSIX `ValueError` escape on paths with embedded NUL bytes (property P8, caught by CI).

MCP was not used: Context7 is disabled in `.kiro/settings/mcp.json`, and `/security-gate` / `/spec-drift` are steering commands, not MCP tools.

[Read the full story](docs/KIRO_USAGE.md).
