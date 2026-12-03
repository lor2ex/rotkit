# Design: Rotkit core

## Modules (src/rotkit)
- `models.py` - frozen dataclasses: `Severity` (str enum), `ActionProposal(kind, summary, body)`, `Finding`, `ScanContext(root: Path, clock: Callable[[], datetime], http: HttpClient, options: Mapping[str, str])`, `ScanResult(findings, errors)`. Helper `make_id(detector, subject)`.
- `scoring.py` - `ramp(x, lo, hi, max_pts) -> float` (0 below lo, linear to max_pts at hi, flat after), `clamp_score(x) -> int`, `severity_for(score) -> Severity`, constants block.
- `safe_io.py` - `confine(root, candidate) -> Path | None`, `iter_text_files(root)`, `run_git(args, cwd)`, `HttpClient` protocol, `RealHttp` (httpx, allowlist, limits), `FakeHttp` for tests (maps URL -> bytes/JSON).
- `registry.py` - `register` decorator, `get(name)`, `all_detectors()`, `discover()` (imports modules in rotkit's own `detectors` package via pkgutil AND every entry point in group `rotkit.detectors` via `importlib.metadata.entry_points`). Apps declare in their pyproject: `[project.entry-points."rotkit.detectors"]` `necropip = "necropip.detector"`.
- `reporters/` - `text.py`, `json_.py`, `html.py` + `templates/graveyard.html.j2`; shared `sanitize(text, limit=500)`.
- `cli.py` - argparse (no extra deps), `__main__.py` -> `cli.main`.

## Scoring formula pattern
`score = clamp(sum(signal_i))` where each signal is `ramp(...)` or a fixed bonus. Weights live as constants so apps can import and tune.

## HTML "graveyard" report
Single page, dark theme with CSS variables, tombstone cards in a CSS grid sorted by rot score. Each card: icon + severity word, subject (monospace), title, rot score bar with numeric label, evidence list, proposal text in a collapsible `<details>` (no JS). Header: counts per severity, generated_at, tool version. Footer: how to read the score. Include `@media (prefers-reduced-motion)` and `@media (prefers-color-scheme: light)` fallbacks. Fog/glow effects are pure CSS and disabled under reduced motion.

## Error handling
Detectors run in isolation; errors become `{detector, message}` entries (message sanitized). CLI prints a one-line summary and exits per R5.3.

## Property-based tests (map to requirements)
- P1 (3.2) for any ints/floats: `clamp_score` in [0,100].
- P2 (3.3) `ramp` monotonic non-decreasing in x.
- P3 (1.3) `severity_for` monotonic and covers all 0..100.
- P4 (1.2) `make_id` stable and independent of other fields.
- P5 (4.5) rendering twice gives identical bytes.
- P6 (4.2) JSON report round-trips and findings are sorted.
- P7 (4.3/4.6) for arbitrary text in title/detail/subject, HTML contains no raw `<script` or unescaped `<` from input.
- P8 (7.1) `confine` never returns a path outside root for arbitrary relative strings including `..` and absolute paths.
