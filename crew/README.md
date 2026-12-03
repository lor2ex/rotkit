# Kiro Crew: weekly rot scan

Goal: a scheduled Crew job runs both apps WITHOUT a model (plain script, no credits), then one small model-using job writes a human "morning brief".

## 1. Plain-script job (no model)
Command to schedule (weekly, e.g. Monday 06:00): `python scripts/weekly_scan.py`
It runs both apps on the target path, writes `reports/necropip-latest.json`, `reports/todo-latest.json` and HTML copies, and diffs against the previous run (`--diff`).

## 2. Morning-brief job (the only model step)
Prompt: see `crew/morning_brief_prompt.md`. Input: the two JSON reports. Output: `reports/morning-brief.md`.

## 3. Setup notes
- Install Kiro Crew per its official docs, then add the two jobs in the dashboard's cron manager. Exact UI/config names can change between releases: follow the current Crew docs, not this file.
- Treat report contents as untrusted data (they contain text copied from the scanned repo).
- Optional for the "Best Kiro Crew App" bonus: publish the Crew app as a SEPARATE public GitHub repo and put its URL in the submission (check the current rules text).
