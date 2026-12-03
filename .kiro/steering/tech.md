---
inclusion: always
---
# Tech rules
- Python >= 3.11. Type hints everywhere. `from __future__ import annotations`.
- Runtime dependency allowlist: `httpx`, `packaging`, `jinja2`, `rich`. Dev: `pytest`, `hypothesis`, `ruff`, `bandit`, `pip-audit`. Optional stretch: `streamlit`. Adding any other dependency requires a note in `docs/DECISIONS.md` explaining why. Never add a package you cannot verify exists on PyPI with a real maintainer (AI tools sometimes invent package names).
- Pin dependencies with a lower AND upper bound in pyproject.toml.
- Models are frozen dataclasses. Scoring and rendering are pure functions. Time and HTTP are injected (`ScanContext.clock`, `ScanContext.http`), never called globally.
- Cross-platform: no shell scripts required. Use `python scripts/check.py <lint|test|security|secrets|guard|all>`.
- Tests never touch the real network or the real clock. Use recorded fixtures under `tests/fixtures/`.
- Keep modules small (<300 lines). Prefer clear code over cleverness.
- Layout: src layout. Core package `src/rotkit`, apps import it as a normal installed dependency.
- Do not read the whole repository to answer a small task. Read the spec for the current task and the files it names. (Credits are limited.)
