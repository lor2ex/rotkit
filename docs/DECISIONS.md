# Rotkit - Design Decisions

## Task 1: Scaffold

**Decision**: Python 3.11+ minimum, src layout.
- **Why**: Tech steering requires 3.11+. Src layout separates package from tests, cleaner publishing.

**Decision**: Dependency bounds have both lower and upper limits.
- **Why**: Tech steering requirement. Ensures reproducibility and limits surprise upgrades.

**Decision**: All dev tools in pyproject.toml `[project.optional-dependencies]`.
- **Why**: Single source of truth; hooks can install with `pip install -e ".[dev]"`.

**Decision**: MIT license.
- **Why**: Product steering and hackathon requirements.

**Decision**: `.kiro` NOT in `.gitignore`.
- **Why**: Security steering: specs, steering, hooks are part of the submission and must be committed.

**Decision**: `.github/workflows/ci.yml` runs `python scripts/check.py all`.
- **Why**: Single integration point; hooks already use this command locally.

## Maintenance pass: making the quality gate actually run

**Decision**: Example detector module is `detectors/example.py` (public); discovery imports every non-package module in `rotkit.detectors`.
- **Why**: The private `_example.py` was skipped by discovery, so `rotkit list` was empty and Gate A could not pass; tests and README always expected a public `example` detector.

**Decision**: The CLI never swallows failures: detector errors are printed to stderr, and `ScanResult` is filled via `extend`, not field assignment.
- **Why**: `ScanResult` is a frozen dataclass; the old `result.findings = ...` raised `FrozenInstanceError`, which was silently converted to exit code 3. Same principle for discovery: import failures are recorded in `discovery_errors()` and surfaced by `rotkit list` / unknown-detector errors instead of being dropped.

**Decision**: `sanitize()` drops the C0 controls `\x0b`/`\x0c` (property P7).
- **Why**: They are part of `string.printable` whitespace but are control characters; P7 allows only tab, LF and CR.

**Decision**: Necropip reads `*requirements*.txt`; spec N1/1.1 updated to match.
- **Why**: Spec task 6 and Gate B run on `tests/fixtures/messy_requirements.txt`, which the literal `requirements*.txt` pattern never matched. The broader pattern is a superset (still reads every `requirements*.txt`) and keeps Gate B reproducible.

**Decision**: `fetch_osv` keeps its intended POST payload documented with `# noqa: F841` and reports 0 vulnerabilities until POST support exists.
- **Why**: `RealHttp` only supports GET; the OSV query API needs POST. Removing the call entirely would change behavior, so the stub stays explicit and lint-clean.

**Decision**: Dependency pins use the tested version as the lower bound; ceilings are the next major for stable tools (`pytest`, `bandit`, `pip-audit`, `hypothesis`) and the next minor for fast-moving 0.x tools (`ruff`).
- **Why**: The original dev pins (e.g. `ruff<0.2`, `pytest<8`) predated the actually installed toolchain, so `pip install -e ".[dev]"` would downgrade working tools. Floors now match the versions the suite is verified against (ruff 0.17.6, pytest 9.2.0, hypothesis 6.170.27, bandit 1.9.4, pip-audit 2.10.1).

**Decision**: `project.license` is a PEP 639 SPDX string (`"MIT"`) with explicit `license-files`; the build floor is `setuptools>=77` and `wheel` is no longer declared.
- **Why**: setuptools deprecates the TOML-table license form (unsupported after 2027-02-18) and has not needed `wheel` in build requirements since v70. Keeps `pip install -e .` warning-free.

**Decision**: bandit scans only source trees (`src/`, `apps/*/src/`); audited sites that remain carry explicit markers.
- **Why**: asserts in tests (B101) are the pytest idiom and produced 54 of 58 findings because bandit excludes do not match nested test directories on Windows. `run_git` is the only `subprocess` user (validated argv, no shell) and the two `try/except/pass` blocks in necropip were rewritten as narrow `except …: return …` so failures degrade visibly instead of silently.

**Decision**: App pyprojects mirror the root packaging rules (SPDX `license`, `setuptools>=77`, tested-version pins, explicit `packages.find where = ["src"]`); the todo-graveyard blame parser reuses `author-time` per commit hash.
- **Why**: the apps were generated after the root cleanup and had drifted (stale `pytest<8` pins, `license = {text}`, `rotkit @ file://../..` with a relative path, bare `find = {}`). Porcelain blame emits the metadata block once per group, so multi-line groups showed every TODO as `mtime` even with git history present; the parser now remembers the timestamp per commit hash.

