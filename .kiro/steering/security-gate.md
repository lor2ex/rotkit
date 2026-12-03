---
inclusion: manual
---
# /security-gate
Run `python scripts/check.py all` and `python scripts/check.py security`. Report results in a short table: tool, status (passed / failed / NOT RUN), top findings. If a tool is not installed say NOT RUN - never claim a pass. Fix real findings (not by silencing rules). Then re-read `.kiro/steering/security.md` and list any rule the current code violates. Append one line to `docs/KIRO_USAGE.md` describing what this gate caught.
