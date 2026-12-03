---
inclusion: always
---
# Product: Rotkit (Kiroween 2026, category: Skeleton Crew)

## One-line pitch
Rotkit is a tiny Python skeleton for "rot detectors": plug in a detector, get a 0-100 rot score, a spooky-but-accessible "graveyard" report, a CI gate and a Kiro Crew schedule. Two real apps are built on it.

## The two apps (separate folders, required by the category)
- `apps/necropip` - finds dead / abandoned / vulnerable / outdated Python dependencies and proposes replacements.
- `apps/todo-graveyard` - finds forgotten TODO/FIXME/HACK comments, ages them with `git blame`, and drafts issue text.

## Who it is for
Python developers and small teams who accumulate silent technical debt.

## Hard constraints
- NO language model is called at runtime by the apps. All detection is deterministic code. (Cheap, safe, reproducible demo.)
- Rotkit never modifies the scanned project. It only reports and drafts proposals as text.
- Everything user-visible is in English.
- Hackathon rules: public GitHub repo, open-source LICENSE file, `/.kiro` committed (never in .gitignore), `apps/` has two separate folders, demo video < 3 min.

## Judging map (each criterion = 20%)
- Impact: real problem, real users -> clear README quickstart, sample reports.
- Kiro implementation: specs + steering + hooks + (optional) MCP + property-based tests + Crew. Log every real use in `docs/KIRO_USAGE.md`.
- Design: one polished self-contained HTML report ("graveyard"), consistent CLI output.
- Innovation: the skeleton idea - "add a detector in ONE file".
- Presentation: demo story = scan a messy sample project -> graveyard report -> add a new detector in one file live -> Crew weekly job.

## Language/metaphor
Severity names: fresh, aging, decaying, dead. Findings are "tombstones". Keep humor light; never reduce clarity.

## Non-goals
Auto-fixing code, web accounts, databases, LLM calls, Windows-only or Linux-only features.
