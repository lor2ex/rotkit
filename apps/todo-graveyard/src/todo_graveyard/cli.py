"""CLI wrapper for todo-graveyard."""

from __future__ import annotations

import sys

from rotkit.cli import main as rotkit_main


def main(argv: list[str] | None = None) -> int:
    """CLI entry point for todo-graveyard.

    Wraps `rotkit scan todo-graveyard` for convenience.

    Usage:
        todo-graveyard [PATH] [--format text|json|html] [--fail-on SEVERITY]
    """
    if argv is None:
        argv = sys.argv[1:]

    # Insert "scan todo-graveyard" prefix when the caller omits it.
    if not argv or argv[0] != "scan":
        new_argv = ["scan", "todo-graveyard"] + list(argv)
    else:
        new_argv = list(argv)

    return rotkit_main(new_argv)


if __name__ == "__main__":
    raise SystemExit(main())
