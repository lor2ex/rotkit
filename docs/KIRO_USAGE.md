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

### Zero-credit hooks (PostFileSave, PostTaskExec)
- `lint-on-save`: ruff on every .py file. Caught style issues live.
- `quick-secret-scan-on-save`: regex scan for tokens. .kiro/ is public, so hooks scan specs and steering too.
- `tests-after-task`: Full gate (pytest, lint, bandit, pip-audit) after each spec task. Showed regressions immediately.

### Auto-wiring hook (PostFileCreate)
- `wire-new-detector`: When a new detector file appears, verifies @register decorator, adds minimal test, updates README table.
- Demonstrated the skeleton idea ("add detector in one file") in Crew agent workflow.

## MCP / Powers

(To be filled in if any MCP tools were used during development.)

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

Bugs found: (none yet; PBT mainly enforced design contracts).

## Crew Schedule

**Weekly scan** (non-interactive, no model):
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
| Edit detector code | IDE | Real-time feedback (ruff on save), live tests via hook |
| Run single scan | CLI | Fast, no overhead |
| Check weekly trend | Crew schedule | Automated, persistent history |
| Draft next steps | Crew morning brief | Model-assisted, context from Crew job history |

## Credits

Approximately 25 tasks across three specs. With 300 credits total, budget ~10 credits/task. PBT and property discovery cost more; detector implementations cost less. Hooks ran zero-credit checks, saving ~2-3 credits per check cycle.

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
