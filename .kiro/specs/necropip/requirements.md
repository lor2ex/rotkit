# Requirements: Necropip (app 1, folder apps/necropip)

## Introduction
Necropip scans Python dependency files and reports packages that are abandoned, vulnerable or outdated, with curated replacement hints. Built on Rotkit as a single detector module.

## Requirements
N1 Parsing
1.1 THE system SHALL read `*requirements*.txt` (e.g. `requirements.txt`, `requirements-dev.txt`, `messy_requirements.txt`) and `pyproject.toml` (`project.dependencies` only) in the scan root.
1.2 WHEN a line is a comment, blank, option (`-r`, `-e`, `--...`), URL or VCS reference, THE parser SHALL skip it and record a warning, never raise.
1.3 Package names SHALL be canonicalized (PEP 503) and validated by the regex `^[a-z0-9]([a-z0-9._-]*[a-z0-9])?$` before any URL is built.
1.4 THE parser SHALL read at most 200 dependencies per scan and warn when truncating.

N2 Signals
2.1 THE detector SHALL query `https://pypi.org/pypi/<name>/json` and extract: latest version, date of the most recent release upload, `Development Status :: 7 - Inactive` classifier, whether the pinned version is yanked.
2.2 WHEN a version is pinned with `==`, THE detector SHALL query OSV (`POST https://api.osv.dev/v1/query`, ecosystem PyPI) and count known vulnerabilities for that exact version.
2.3 THE detector SHALL compare the pinned version with the latest and compute how many major versions behind it is.
2.4 THE detector SHALL consult the curated file `data/replacements.json` (name -> {replacement, kind: abandoned|renamed|stdlib, note, source_url}).

N3 Scoring (constants in necropip/scoring_weights.py)
3.1 Months since last release: ramp 0 pts at <=12 months to 35 pts at >=48 months.
3.2 Inactive classifier: +30. Yanked pinned version: +20.
3.3 Known vulnerabilities: +12 each, capped at +36.
3.4 Major versions behind: +8 each, capped at +16.
3.5 Curated kind abandoned: +40; renamed: +25; stdlib: +10.
3.6 THE total SHALL be clamped by Rotkit's clamp_score.

N4 Output
4.1 Each Finding SHALL have subject = canonical package name, evidence with the raw signals, and a Proposal (kind `replace`, or `upgrade`, or `review`) containing human-readable text and, when a replacement exists, an example `requirements.txt` line change. Text only.
4.2 THE app SHALL expose CLI `necropip [PATH]` equal to `rotkit scan necropip PATH`.

N5 Resilience and safety
5.1 IF PyPI or OSV is unreachable or returns an error for a package, THEN THE finding SHALL be marked `evidence.lookup = "failed"` and scored only from offline signals.
5.2 Results SHALL be cached in memory per scan to avoid duplicate requests.
5.3 All network rules of Rotkit R7.3 apply with the host allowlist {pypi.org, api.osv.dev}.

N6 (stretch) Paste-box web demo
6.1 WHERE the stretch task is implemented, THE web page SHALL accept pasted requirements text up to 20 KB and 100 dependencies, rate limit per session, store nothing, and render the same HTML report.
