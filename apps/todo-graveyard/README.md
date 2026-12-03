# todo-graveyard

Rotkit detector for stale `TODO`, `FIXME`, `HACK`, and `XXX` comments.
It scores each comment by age, tag severity, and whether it references a ticket,
then emits a draft issue proposal for every finding.

---

## Install

```bash
pip install -e apps/todo-graveyard/
```

Rotkit core must also be installed (it is a dependency, so this is automatic
when you use the editable install above from the repo root).

---

## Usage

```bash
# Scan current directory, text report
todo-graveyard .

# Scan a specific path, JSON output
todo-graveyard path/to/project --format json

# HTML report written to a file
todo-graveyard . --format html --out report.html

# Fail CI when any finding is "decaying" (score >= 50)
todo-graveyard . --fail-on decaying

# Via rotkit directly
rotkit scan todo-graveyard . --format json
```

Exit codes match rotkit convention:  
`0` — no findings at or above `--fail-on` threshold  
`1` — at least one finding at or above threshold  
`2` — usage error  
`3` — detector error

---

## Scoring table

| Factor | Points |
|--------|--------|
| Age ≤ 30 days | 0 |
| Age linear ramp 30 → 730 days | 0 → 60 |
| Age ≥ 730 days (2 years) | 60 |
| Tag: `FIXME` | +15 |
| Tag: `HACK` | +15 |
| Tag: `XXX` | +10 |
| Tag: `TODO` | +0 |
| No ticket reference (`#123`, `ABC-123`, URL) | +10 |
| Comment text shorter than 8 characters | +5 |

Maximum raw score: **100** (clamped).

Severity bands (rotkit standard):

| Score | Severity |
|-------|----------|
| 0–24 | fresh |
| 25–49 | aging |
| 50–74 | decaying |
| 75–100 | dead |

---

## Example output

```text
todo-graveyard scan — 4 findings

  dead   95  src/auth/session.py:42   HACK: bypass token check for legacy clients
  dead   85  src/db/migrations.py:7   FIXME: rollback logic missing
  aging  35  src/api/routes.py:103    TODO: add rate limiting (#456)
  fresh  15  tests/test_utils.py:88   XXX: clean up after refactor
```

Equivalent comments in context:

```python
# src/auth/session.py  (committed 2021-03-10)
# HACK: bypass token check for legacy clients
#  → score 95 (HACK +15, age ~1400 days → 60, no ticket +10, short text +5) → dead

# src/db/migrations.py  (committed 2022-08-01)
# FIXME: rollback logic missing
#  → score 85 (FIXME +15, age ~880 days → 60, no ticket +10) → dead

# src/api/routes.py  (committed 2024-10-01)
# TODO: add rate limiting (#456)
#  → score 25 (age ~90 days → 15, no short-text, has ticket) → aging

# tests/test_utils.py  (committed 2024-12-20)
# XXX: clean up after refactor
#  → score 15 (age 11 days → 0, XXX +10, no ticket, short) → fresh
```

---

## Safety notes

**Privacy — no author information is ever emitted.**  
`git blame` is used only to determine how old a line is; author names and
email addresses are never read, stored, or included in findings, proposals,
or reports.

**Comment detection — not plain text search.**  
The scanner only matches markers that appear after a recognised comment
character (`#`, `//`, `/*`, `*`, `--`, `<!--`, `;`).  A bare `TODO:` in a
string literal or prose is ignored.

**Git-safe.**  
All `git` calls use a fixed argument list (no shell expansion).  The scanner
respects `.gitignore` by using `git ls-files`; in non-git directories it
walks the tree and skips the same set of well-known build/dependency
directories.

**Binary and large files are skipped.**  
Files larger than 1 MB, or containing a NUL byte in the first 8 KB, are
silently skipped.
