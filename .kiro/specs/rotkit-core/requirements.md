# Requirements: Rotkit core (the skeleton)

## Introduction
Rotkit is a small Python library + CLI that turns any "rot detector" into a scored, reportable, schedulable check. Apps are built by adding detectors. Terms: **Finding** (one detected item), **Detector** (code that yields findings), **Rot score** (integer 0-100), **Proposal** (text-only suggested action), **Report** (rendered output).

## Requirements

### R1 Findings
1.1 THE Finding model SHALL contain: schema_version, id, detector, subject, title, detail, rot_score (int), severity, evidence (flat mapping of str to str|int|float|bool|None), proposal (optional).
1.2 WHEN the same detector reports the same subject in two scans, THE Finding id SHALL be identical (first 12 hex chars of sha256 over "detector\0subject").
1.3 THE severity SHALL be derived only from rot_score: 0-24 fresh, 25-49 aging, 50-74 decaying, 75-100 dead.

### R2 Detector contract and registry
2.1 A Detector SHALL be a class with a unique string `name` and a method `scan(ctx) -> Iterable[Finding]`, registered with the `@register` decorator.
2.2 WHEN a new module containing a registered detector is placed in a detectors package, THE CLI `list` command SHALL show it without any other code change.
2.2a Installed apps SHALL be discovered through the Python entry-point group `rotkit.detectors` (value = importable module that registers its detector), so `rotkit scan necropip` works after `pip install -e apps/necropip`.
2.3 IF a detector raises an exception, THEN THE runner SHALL record an error entry for that detector, continue with the others, and finish with exit code 3.
2.4 THE ScanContext SHALL carry: root path, injected clock, injected http client, options mapping. Detectors SHALL NOT call the real clock or network directly.

### R3 Scoring
3.1 Scoring helpers SHALL be pure functions without I/O.
3.2 THE rot_score SHALL always be clamped to 0..100.
3.3 FOR a ramp signal, a larger input SHALL never produce fewer points (monotonic).
3.4 All weights and thresholds SHALL live in one module (`scoring.py`) as named constants.

### R4 Reporters
4.1 THE system SHALL render reports as text (terminal), JSON and HTML.
4.2 THE JSON report SHALL include schema_version, tool_version, generated_at, summary counts per severity, errors, and findings sorted by rot_score descending then id.
4.3 THE HTML report SHALL be one self-contained file: no external requests, CSP meta tag `default-src 'none'; style-src 'unsafe-inline'`, no scripts, Jinja2 autoescape on.
4.4 THE HTML report SHALL be accessible: sufficient contrast, severity conveyed by text and icon (not color alone), keyboard-readable order, `prefers-reduced-motion` respected, valid `lang` and title.
4.5 GIVEN the same findings and the same clock, THE reporters SHALL produce byte-identical output.
4.6 Untrusted strings SHALL be length-limited to 500 characters and stripped of control characters before rendering.

### R5 CLI
5.1 `rotkit scan <detector> [PATH] [--format text|json|html] [--out FILE] [--fail-on fresh|aging|decaying|dead] [--now ISO8601] [--diff PREVIOUS.json]`.
5.2 `rotkit list` SHALL print registered detectors.
5.3 Exit codes: 0 ok; 1 at least one finding at or above --fail-on; 2 usage error; 3 detector error.
5.4 WHEN `--diff` is given, THE report SHALL mark each finding as new or unchanged and list resolved ids.

### R6 Proposals
6.1 A Proposal SHALL be data only: kind, summary, body (text).
6.2 THE system SHALL NOT modify scanned files, apply patches, open pull requests or call any write API.
6.3 `rotkit propose` SHALL write proposal files only inside an explicit `--out-dir`.

### R7 Safe IO
7.1 Every path SHALL be resolved and confined to the scan root; symlinks leaving the root SHALL be skipped.
7.2 Subprocess calls SHALL use argument lists, shell=False, a timeout, and `--` before paths.
7.3 THE http client SHALL allow only https, per-detector allowlisted hosts, 10 s timeout, 5 MB max body, max 200 requests per scan, no cross-host redirects, at most 2 retries with backoff.
7.4 Files larger than 1 MB or containing NUL bytes SHALL be skipped.

### R8 Headless / Crew
8.1 `python -m rotkit scan ... --format json --out reports/latest.json` SHALL run non-interactively with no model call.
8.2 THE repository SHALL contain `crew/` with scheduling instructions and a morning-brief prompt (the only step that uses a model).

### R9 Repository compliance
9.1 THE repo SHALL contain an OSI license file (MIT), SECURITY.md, README quickstart, `docs/KIRO_USAGE.md`, `/.kiro` (not git-ignored) and two separate app folders under `apps/`.
