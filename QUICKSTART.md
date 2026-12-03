# Rotkit Quick Start

## Installation

```bash
pip install -e .
```

## Try the CLI

```bash
# List registered detectors
rotkit list

# Scan current directory with example detector
rotkit scan example .

# Output as text (default)
rotkit scan example . --format text

# Output as JSON
rotkit scan example . --format json --out report.json

# Output as HTML
rotkit scan example . --format html --out report.html

# Scan specific directory
rotkit scan example /path/to/scan

# Fail on specific severity level (default: fresh)
rotkit scan example . --fail-on decaying

# Using --now for reproducible timestamps
rotkit scan example . --now 2026-01-01T12:00:00Z --format json

# Compare with previous scan
rotkit scan example . --format json --out latest.json --diff previous.json
```

## Exit Codes

- `0` - No findings at or above `--fail-on` threshold
- `1` - At least one finding at or above threshold
- `2` - Usage error (bad arguments)
- `3` - Detector error during scan

## Example Detector

The `example` detector finds files named `old_*` and flags them as "aging" (rot_score=50).

Create a test file:
```bash
touch old_config.txt
rotkit scan example .  # Should find it
```

## Development

Install dev dependencies:
```bash
pip install -e ".[dev]"
```

Run tests:
```bash
pytest tests/
```

Run all checks:
```bash
python scripts/check.py all
```

Individual checks:
```bash
python scripts/check.py lint        # ruff
python scripts/check.py test        # pytest
python scripts/check.py security    # bandit, pip-audit, gitleaks
python scripts/check.py secrets     # Regex scan for tokens
python scripts/check.py guard       # .kiro present, LICENSE present, etc.
```

## Add a Detector

Create `src/rotkit/detectors/my_detector.py`:

```python
from rotkit.models import Finding, ScanContext
from rotkit.registry import register
from rotkit.scoring import clamp_score, severity_for

@register
class MyDetector:
    name = "my_detector"

    def scan(self, ctx: ScanContext):
        # ctx.root - scan root path
        # ctx.clock() - current time (injected)
        # ctx.http - HTTP client (injected)
        # ctx.options - string options dict
        
        findings = []
        for file in ctx.root.rglob("*.py"):
            if "TODO" in file.read_text():
                score = clamp_score(30)
                severity = severity_for(score)
                findings.append(Finding(
                    detector=self.name,
                    subject=str(file.relative_to(ctx.root)),
                    title="TODO found",
                    rot_score=score,
                    severity=severity,
                ))
        return findings
```

Then:
```bash
rotkit list              # Your detector appears here
rotkit scan my_detector .
```

For installed apps, register in `pyproject.toml`:
```toml
[project.entry-points."rotkit.detectors"]
my_app = "my_app.detector"
```

Then `pip install -e .` and `rotkit scan my_app` works.

## Reports

Three formats:

1. **Text**: Terminal-friendly, one finding per line
2. **JSON**: Structured data for scripting, findings sorted by score
3. **HTML**: "Graveyard" dark-themed report, single self-contained file, CSP headers, no external resources

All reports are deterministic (byte-identical for same findings + timestamp).
