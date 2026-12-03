#!/usr/bin/env python3
"""Plain-script weekly job (no model, no credits). Usage: python scripts/weekly_scan.py [TARGET_PATH]"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REPORTS = ROOT / "reports"


def main(argv: list[str]) -> int:
    target = argv[1] if len(argv) > 1 else "."
    REPORTS.mkdir(exist_ok=True)
    rc = 0
    for app, stem in (("necropip", "necropip"), ("todo-graveyard", "todo")):
        json_out = REPORTS / f"{stem}-latest.json"
        prev = REPORTS / f"{stem}-previous.json"
        if json_out.exists():
            prev.write_bytes(json_out.read_bytes())
        cmd = [sys.executable, "-m", "rotkit", "scan", app, target, "--format", "json", "--out", str(json_out)]
        if prev.exists():
            cmd += ["--diff", str(prev)]
        rc |= subprocess.run(cmd, check=False).returncode  # noqa: S603 fixed argv
        subprocess.run([sys.executable, "-m", "rotkit", "scan", app, target, "--format", "html",
                        "--out", str(REPORTS / f"{stem}-latest.html")], check=False)  # noqa: S603
    return 0 if rc in (0, 1) else rc  # exit 1 only means "findings present"


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
