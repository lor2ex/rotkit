---
inclusion: fileMatch
fileMatchPattern: "**/tests/**/*.py"
---
# Testing rules
- Use pytest + Hypothesis. Each requirement with an invariant gets at least one property-based test; name it `test_prop_<requirement>_<what>`.
- Hypothesis settings: `max_examples=100`, `deadline=None` for anything touching the filesystem.
- Property targets: scoring bounded 0..100 and monotonic; severity thresholds monotonic; Finding ids stable; reporters deterministic; JSON round-trip; HTML never contains raw `<script` for arbitrary text; path confinement for arbitrary path strings; requirements/TODO parsers never raise on arbitrary input.
- Network is faked with `FakeHttp` returning fixtures. Time is faked with a fixed clock.
- When a property test fails, keep the minimal counterexample as a regular regression test and note the bug in `docs/KIRO_USAGE.md` (this is evidence for the judges that PBT found real issues).
