# Necropip

A Python dependency scanner that finds abandoned, vulnerable, and outdated packages.

Built on [Rotkit](../../).

## Installation

```bash
pip install -e .
```

## Usage

Scan `requirements.txt` in current directory:

```bash
necropip .
```

Output as JSON:

```bash
necropip . --format json --out report.json
```

Output as HTML ("graveyard" report):

```bash
necropip . --format html --out report.html
```

Equivalent to:

```bash
rotkit scan necropip . --format json
```

## What it checks

For each dependency found in `requirements*.txt` or `pyproject.toml`:

- **Last release date**: Months since most recent release
- **Inactive status**: PyPI "Development Status :: 7 - Inactive" classifier
- **Yanked versions**: Flagged by PyPI as withdrawn
- **Outdatedness**: Major versions behind the latest release
- **Known vulnerabilities**: Counts from OSV database
- **Known replacements**: Curated list of abandoned/renamed/stdlib packages

## Rot Score

Each dependency gets a "rot score" 0-100:

- **Fresh (0-24)**: Current, no issues detected
- **Aging (25-49)**: Outdated or minor concerns; monitor
- **Decaying (50-74)**: Serious concerns; consider updating soon
- **Dead (75-100)**: Strongly recommend action (abandoned, vulnerable, or yanked)

## Network Safety

- **Allowlist**: Only connects to `pypi.org` and `api.osv.dev`
- **Timeout**: 10 seconds per request
- **Size limit**: 5 MB max response
- **Request cap**: 200 requests per scan
- **Never modifies**: Only reads and reports, never edits your code

## Scoring Details

Signals combined to compute rot score:

| Signal | Points | Trigger |
|--------|--------|---------|
| Months since release | 0–35 | Ramp from 12 to 48 months |
| Inactive classifier | +30 | PyPI marks "Development Status :: 7" |
| Yanked version | +20 | Package version withdrawn on PyPI |
| Vulnerabilities | +12 each, max +36 | OSV database |
| Major versions behind | +8 each, max +16 | Latest vs. pinned |
| Abandoned (curated) | +40 | Known replacement available |
| Renamed (curated) | +25 | Package was renamed |
| In stdlib (curated) | +10 | Available in Python standard library |

Final score clamped to [0, 100].

## Example Output

For `tests/fixtures/messy_requirements.txt`:

```
pycrypto==2.6.1          → Dead (95/100) - Abandoned, use pycryptodome
nose==1.3.7              → Dead (87/100) - Abandoned, use pytest
mock==3.0.5              → Aging (25/100) - In stdlib as unittest.mock
enum34==1.1.6            → Fresh (10/100) - In stdlib as enum
futures==3.3.0           → Fresh (10/100) - In stdlib as concurrent.futures
unittest2==1.1.0         → Fresh (10/100) - In stdlib as unittest
```

## Safety Notes

1. This tool **never modifies** your code. It only reads and reports.
2. Network access is restricted to PyPI mirrors and OSV (CVE) database.
3. Pinned dependencies are preferred (more accurate vulnerability data).
4. The curated replacements list is hand-verified and updated as packages evolve.

## See Also

- [Rotkit](../../) - The rot detector framework
- [PyPI](https://pypi.org) - Python Package Index
- [OSV](https://osv.dev) - Open Source Vulnerabilities database

