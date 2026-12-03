# Rotkit

A tiny Python skeleton for "rot detectors": plug in a detector, get a 0-100 rot score, a spooky-but-accessible "graveyard" report, a CI gate and a Kiro Crew schedule.

## Quick Start

### Installation

```bash
pip install -e .
```

### Your first scan

```bash
rotkit list              # Show registered detectors
rotkit scan example      # Scan with the example detector
rotkit scan example --format html --out report.html
```

### Exit codes

- `0` - no findings at or above `--fail-on` (default: fresh)
- `1` - at least one finding at or above `--fail-on`
- `2` - usage error
- `3` - detector error

## Add a detector in one file

A detector is a single Python file with a class and one method. See `src/rotkit/detectors/example.py` for a minimal example.

Create `src/rotkit/detectors/my_detector.py`:

```python
from rotkit.models import Finding
from rotkit.registry import register
from rotkit.models import ScanContext

@register
class MyDetector:
    name = "my_detector"

    def scan(self, ctx: ScanContext):
        # Yield Finding objects
        # ctx.root - scan root
        # ctx.clock() - injected time
        # ctx.http - injected http client
        yield Finding(
            detector="my_detector",
            subject="something",
            title="A finding",
            detail="Details here",
            rot_score=50,
            severity="aging",
            evidence={},
        )
```

Then:

```bash
rotkit list              # Your detector appears here
rotkit scan my_detector  # It runs
```

For installed apps, register in `pyproject.toml`:

```toml
[project.entry-points."rotkit.detectors"]
my_app = "my_app.detector"
```

Then `pip install -e .` and `rotkit scan my_app` works.

## Detectors

| Detector | Purpose | Status |
|----------|---------|--------|
| example | Finds files named `old_*` (demo) | ✅ Core |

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

### In code

```python
from rotkit.models import Finding, ScanContext
from rotkit.registry import get
from rotkit.safe_io import RealHttp
from datetime import datetime
from pathlib import Path

detector = get("example")
ctx = ScanContext(
    root=Path("."),
    clock=lambda: datetime.now(datetime.UTC),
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

## Development

```bash
pip install -e ".[dev]"
python scripts/check.py all    # Lint, test, security
pytest tests/
ruff check src/
```

## License

MIT - see LICENSE file.
