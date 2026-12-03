---
inclusion: always
---
# Repository layout (target)
```
.kiro/                       steering, specs, hooks  (MUST be committed)
src/rotkit/                  the skeleton (core library + CLI)
  models.py scoring.py safe_io.py registry.py cli.py
  reporters/{text.py,json_.py,html.py,templates/graveyard.html.j2}
  detectors/_example.py      tiny example detector used in docs and tests
apps/necropip/               app 1 (own pyproject.toml, src/necropip, tests, README)
apps/todo-graveyard/         app 2 (own pyproject.toml, src/todo_graveyard, tests, README)
crew/                        Kiro Crew schedule instructions + morning-brief prompt
docs/                        README assets, KIRO_USAGE.md, DECISIONS.md, demo/ (GitHub Pages)
scripts/check.py             cross-platform quality gate
tests/                       core tests
LICENSE (MIT) SECURITY.md README.md .gitignore pyproject.toml
```
Rules: apps depend on `rotkit` only through its public API (`rotkit.models`, `rotkit.registry`, `rotkit.scoring`, `rotkit.reporters`). A detector = one file in a `detectors/` package of an app or of rotkit.
