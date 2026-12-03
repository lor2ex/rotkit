# Design: Necropip

## Files
```
apps/necropip/
  pyproject.toml            depends on rotkit (editable path in dev)
  README.md
  data/replacements.json
  src/necropip/{__init__.py,parse.py,sources.py,scoring_weights.py,detector.py,cli.py}
  tests/{fixtures/*.json,test_parse.py,test_detector.py,test_props.py}
```
- `parse.py` - `parse_requirements(text) -> (list[Dep], list[str] warnings)`; `Dep(name, specifier, pinned_version|None)`; uses `packaging.requirements.Requirement` inside try/except.
- `sources.py` - `fetch_pypi(http, name)` and `fetch_osv(http, name, version)` returning small typed dicts; handle JSON errors; never trust shapes (use `.get` and type checks).
- `detector.py` - `@register class NecropipDetector` with `name = "necropip"`; builds Finding per dependency, sorted deterministically.
- `data/replacements.json` - seed ONLY entries you can verify from the package's own PyPI page or README; each has `source_url`. Candidates to verify first: pycrypto -> pycryptodome, nose -> pytest, mock -> unittest.mock (stdlib), enum34 -> enum (stdlib), futures -> concurrent.futures (stdlib), unittest2 -> unittest (stdlib), pep8 -> pycodestyle (renamed), distribute -> setuptools. If you cannot verify an entry offline, mark `"verified": false` and keep it out of scoring until verified.

## Proposal text template
"`<name>` looks <severity>: last release <N> months ago, <V> known vulnerabilities. Consider: <replacement or 'upgrade to <latest>'>. Suggested change: `- <old line>` / `+ <new line>`. Verify compatibility before applying."

## Property tests
- parser never raises for arbitrary text; every returned name matches the validation regex; at most 200 deps.
- score monotonic in months-since-release when other signals fixed.
- replacements lookup is case/underscore/dot insensitive via canonical names.
