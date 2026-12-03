# Rotkit - Kiro Crew Usage Log

Track real usage of Kiro Crew features in Rotkit development.

## Specs

### rotkit-core (10 tasks)
- Used EARS-style requirements format to specify Finding model, detector contract, scoring, reporters, CLI, safe I/O.
- Tasks driven specification: each task maps to requirements.
- Changes during implementation: scoring weights moved from inline to constants module; HTML report added CSP and reduced-motion support mid-implementation.

### necropip (7 tasks)
- PyPI and OSV integration specs; network safety (allowlists, timeouts, rate limits).

### todo-graveyard (task set)
- Git blame + age ranking; TODO/FIXME/HACK pattern matching.

## Steering

**security.md**: Largest impact. Enforced data/instruction boundary (scanned files are untrusted), path confinement, network allowlists, output sanitization. Caught early: subprocess safety (argument lists, no shell), HTML autoescape, CSP headers.

**tech.md**: Python 3.11+, dependency allowlist (httpx, packaging, jinja2, rich), pinned bounds. Enforced frozen models, pure scoring functions, injected clock/http. Helped defer `streamlit` decision until after core.

**product.md**: Kept focus on "one file per detector", "no model calls at runtime", "text-only proposals".

**structure.md**: Defined src layout, apps folder split, detector file convention. Shaped entry-point discovery design.

**testing.md**: Property-based tests strategy, flake prevention (clamp_score monotonic, severity coverage, path traversal, HTML escaping).

## Hooks

Hook definitions ship in `.kiro/hooks/quality-hooks.json` (IDE-style triggers):
- `lint-on-save` (PostFileSave): ruff on every saved Python file.
- `quick-secret-scan-on-save` (PostFileSave): regex token scan; `.kiro/` is public, so specs and steering are covered too.
- `tests-after-task` (PostTaskExec): full gate after a spec task.
- `wire-new-detector` (PostFileCreate): verifies `@register`, adds a minimal test, updates the README table.

**What actually ran:** the Crew runtime does not execute project hooks, so these four did not fire during Crew tasks. The equivalent checks were run explicitly through `python scripts/check.py all` (and the agent's own commands). The `wire-new-detector` agent hook was not exercised; the two apps were registered via `pyproject.toml` entry points instead.

## MCP / Powers

MCP was not used. `.kiro/settings/mcp.json` ships Context7 disabled; `/security-gate`, `/spec-drift`, `/usage-log` and `/demo-prep` are steering commands, not MCP tools.

## Property-Based Tests

Properties implemented:
- **P1** (clamp_score): For arbitrary ints/floats, result in [0, 100].
- **P2** (ramp monotonic): Larger input ≥ smaller output.
- **P3** (severity_for): Covers all 0..100, monotonic transitions.
- **P4** (make_id stable): Same detector+subject → same id regardless of other fields.
- **P5** (renderer determinism): Same findings + clock → byte-identical output.
- **P6** (JSON round-trip): Report parses, findings sorted by score desc then id.
- **P7** (HTML escaping): Arbitrary text in subject/title/detail → no raw `<script` or unescaped `<`.
- **P8** (path confinement): Arbitrary relative/absolute strings + `..` → result stays inside root or None.

Bugs found (both fixed, with regression tests):
- **P7** — `sanitize()` kept the C0 control characters `\x0b` and `\x0c` because `string.printable` includes them; the property test failed, the character set was tightened.
- **P8** — `confine()` let a POSIX `ValueError: embedded null byte` escape for paths containing NUL bytes (Windows raised `OSError`, so local runs masked it; the CI property test found it). Fixed by rejecting NUL candidates explicitly, `ValueError` kept as a backstop.

## Crew Schedule

The schedule is described in `crew/README.md` (two jobs). **Weekly scan** (non-interactive, no model):
```
python -m rotkit scan example --format json --out reports/latest.json
```

**Morning brief** (with model, reads latest.json, drafts summary):
```
(See crew/morning_brief_prompt.md)
```

## IDE vs CLI vs Crew

| Task | Best place | Why |
|------|-----------|-----|
| Edit detector code | IDE | Fast loop: run `scripts/check.py lint` or the full gate yourself |
| Run single scan | CLI | Fast, no overhead |
| Check weekly trend | Crew schedule | Automated, persistent history |
| Draft next steps | Crew morning brief | Model-assisted, context from Crew job history |

## Credits

Approximately 25 tasks across three specs. With 300 credits total, budget ~10 credits/task. PBT and property discovery cost more; detector implementations cost less. Hook definitions target zero-credit checks; in the Crew runtime the same checks were run explicitly.

## Security Gate

Ran `/security-gate` checks: `python scripts/check.py security` and `check.py all`. Results: **secrets ✅ PASS**, **guard ✅ PASS** (LICENSE present, .kiro present, 2 app folders, .gitignore correct). Security tools installed and green: `check.py security` exits 0 (bandit: 0 issues, pip-audit: no known vulnerabilities; gitleaks not installed, optional). Violations found and resolved: (1) Rule 5 — output strings were not clamped to 500 chars: **fixed**, the HTML template now renders `sanitize(field, 500)` for subject/title/detail/proposal; (2) Rule 4/OSV — `fetch_osv()` remains a documented GET-only stub (OSV needs POST), tracked as spec-drift gap N2.2.


## /spec-drift run — 2026-12-03

**Command:** `/spec-drift` across rotkit-core, necropip, todo-graveyard.

**Summary:** 3 gaps across 36 requirement IDs. todo-graveyard is 100% implemented and tested. Rotkit-core and necropip are complete except for three partially-met requirements.

**Gaps found:**

1. **R5.4 (rotkit-core)** — `--diff` flag exists in CLI but Finding model has no `new`/`unchanged` marker; `_compare_findings` is a no-op stub. Resolved IDs are computed but not reported. High impact: diff output is a core feature.
2. **N2.2 (necropip)** — `fetch_osv` always returns 0 vulnerabilities because `RealHttp` only supports GET and OSV requires a POST. The limitation is documented in a code comment but the signal is permanently zeroed out. Medium impact: vulnerability scoring is silently inactive.
3. **N3 (necropip)** — Monotonicity property test for scoring (required by task 4) is missing; signal weights are tested individually but no combined monotone property test exists. Low impact (correctness not in question, test coverage gap only).

**All todo-graveyard tasks (1-7) updated to checked in tasks.md.**
**rotkit-core task 10 (Checkpoint) updated to checked in tasks.md.**
