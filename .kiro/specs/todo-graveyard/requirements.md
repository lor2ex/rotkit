# Requirements: TODO Graveyard (app 2, folder apps/todo-graveyard)

## Introduction
TODO Graveyard finds forgotten TODO/FIXME/HACK/XXX comments in a repository, ages them using git history, and presents them as tombstones. Built on Rotkit as a single detector module.

## Requirements
G1 Discovery
1.1 WHEN the root is a git repository, THE detector SHALL list files with `git ls-files -z -- .`; otherwise it SHALL walk the tree skipping `.git`, `node_modules`, `.venv`, `venv`, `__pycache__`, `dist`, `build`.
1.2 THE detector SHALL skip binary files, files over 1 MB, and files whose resolved path leaves the root.
1.3 THE detector SHALL match tags TODO, FIXME, HACK, XXX only when preceded on the same line by a comment marker (`#`, `//`, `/*`, `*`, `--`, `<!--`, `;`).
1.4 THE detector SHALL read at most 5,000 matches per scan and warn when truncating.

G2 Aging
2.1 WHEN git is available, THE detector SHALL run `git blame --porcelain -- <file>` once per file containing matches and use `author-time` of each matching line.
2.2 IF git is unavailable or the file is untracked, THEN THE age source SHALL be file mtime and `evidence.age_source` SHALL say "mtime".
2.3 Author names and emails SHALL NOT be included in findings or reports (privacy). Only the age is used.

G3 Scoring (constants in todo_graveyard/scoring_weights.py)
3.1 Age in months: ramp 0 pts at <=1 month to 60 pts at >=24 months.
3.2 Tag bonus: FIXME +15, HACK +15, XXX +10, TODO +0.
3.3 No ticket reference (`#123`, `ABC-123`, or a URL) in the comment: +10.
3.4 Comment text shorter than 8 characters ("TODO"): +5.
3.5 Total clamped by Rotkit's clamp_score.

G4 Output
4.1 Subject SHALL be `path:line`; title SHALL be the sanitized comment text (<=120 chars); evidence: tag, age_days, age_source, has_ticket.
4.2 Each Finding SHALL carry a Proposal of kind `issue` with a draft issue title and body (text only), including path:line and age.
4.3 THE CLI `todo-graveyard [PATH]` SHALL equal `rotkit scan todo-graveyard PATH`.

G5 Safety
5.1 Only `git` is executed, with argument lists and `--` before paths (Rotkit R7.2).
5.2 Comment text is untrusted: sanitized, length-limited, and rendered escaped.
