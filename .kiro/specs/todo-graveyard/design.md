# Design: TODO Graveyard

## Files
```
apps/todo-graveyard/
  pyproject.toml  README.md
  src/todo_graveyard/{__init__.py,scan.py,blame.py,scoring_weights.py,detector.py,cli.py}
  tests/{test_scan.py,test_blame.py,test_detector.py,test_props.py}
```
- `scan.py` - `find_todos(text) -> list[Match(line_no, tag, text)]` using one compiled regex; pure and fast.
- `blame.py` - `line_ages(root, relpath, line_numbers, now) -> dict[int, (days, source)]`; parses porcelain output defensively (ignore unknown headers).
- `detector.py` - `@register class TodoGraveyardDetector`, `name = "todo-graveyard"`, deterministic order (score desc, path, line).
- Tests build temporary git repos with `GIT_AUTHOR_DATE` / `GIT_COMMITTER_DATE` set to fixed past dates and `git -c user.name=t -c user.email=t@example.com commit`; skip those tests with a clear message if `git` is missing.

## Property tests
- `find_todos` never raises for arbitrary text (including huge lines and odd Unicode) and every returned line number is within the text.
- score monotonic in age when other signals fixed.
- rendered HTML for arbitrary comment text contains no raw `<script`.
