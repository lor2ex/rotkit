"""CLI wrapper for necropip."""

from __future__ import annotations

import sys

from rotkit.cli import main as rotkit_main


def main(argv: list[str] | None = None) -> int:
    """CLI entry point for necropip.

    Wraps `rotkit scan necropip` for convenience.
    """
    if argv is None:
        argv = sys.argv[1:]

    # Insert "necropip" scan command if not already there.
    if not argv or argv[0] != "scan":
        # Build: rotkit scan necropip <rest>
        new_argv = ["scan", "necropip"] + argv
    else:
        new_argv = argv

    return rotkit_main(new_argv)


if __name__ == "__main__":
    raise SystemExit(main())
