"""Verify the basic structure is in place."""

from pathlib import Path

files_to_check = [
    "pyproject.toml",
    ".gitignore",
    "LICENSE",
    "SECURITY.md",
    "README.md",
    "docs/KIRO_USAGE.md",
    "docs/DECISIONS.md",
    ".github/workflows/ci.yml",
    "src/rotkit/__init__.py",
    "src/rotkit/models.py",
    "src/rotkit/scoring.py",
    "src/rotkit/safe_io.py",
    "src/rotkit/registry.py",
    "src/rotkit/detectors/__init__.py",
    "src/rotkit/detectors/example.py",
    "src/rotkit/reporters/__init__.py",
    "src/rotkit/reporters/text.py",
    "src/rotkit/reporters/json_.py",
    "src/rotkit/reporters/html.py",
    "src/rotkit/reporters/templates/graveyard.html.j2",
    "src/rotkit/cli.py",
    "src/rotkit/__main__.py",
    "tests/__init__.py",
    "tests/conftest.py",
    "tests/test_models.py",
    "tests/test_scoring.py",
    "tests/test_safe_io.py",
    "tests/test_registry.py",
    "tests/test_reporters.py",
]

root = Path(".")
missing = []
for f in files_to_check:
    p = root / f
    if not p.exists():
        missing.append(f)

if missing:
    print(f"Missing files ({len(missing)}):")
    for m in missing:
        print(f"  {m}")
else:
    print(f"OK: all {len(files_to_check)} files in place")
