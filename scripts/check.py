#!/usr/bin/env python3
"""Cross-platform quality gate.

Usage: python scripts/check.py [lint|test|security|secrets|guard|all] [paths...]
Exit code 0 = everything that ran passed. Tools that are not installed are reported
as NOT RUN (never as passed).
"""
from __future__ import annotations

import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MAX_BYTES = 1_000_000

SECRET_PATTERNS = {
    "aws_access_key": re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b"),
    "private_key": re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH |DSA )?PRIVATE KEY-----"),
    "github_token": re.compile(r"\bgh[pousr]_[A-Za-z0-9]{36,}\b"),
    "generic_assignment": re.compile(
        r"(?i)\b(?:api[_-]?key|secret|token|passwd|password)\b\s*[:=]\s*['\"][A-Za-z0-9/+_\-]{20,}['\"]"
    ),
}
SKIP_DIRS = {".git", ".venv", "venv", "node_modules", "__pycache__", ".mypy_cache", ".ruff_cache", ".pytest_cache", ".hypothesis"}


def _run(cmd: list[str]) -> int:
    print("$", " ".join(cmd), flush=True)
    return subprocess.run(cmd, cwd=ROOT, check=False).returncode  # noqa: S603 (fixed arg list)


def _module_available(name: str) -> bool:
    return subprocess.run([sys.executable, "-c", f"import {name}"], capture_output=True, check=False).returncode == 0


def lint(paths: list[str]) -> int:
    if not _module_available("ruff"):
        print("NOT RUN: ruff is not installed (pip install ruff)")
        return 1
    return _run([sys.executable, "-m", "ruff", "check", *(paths or ["."])])


def test(_: list[str]) -> int:
    if not _module_available("pytest"):
        print("NOT RUN: pytest is not installed")
        return 1
    if not any(ROOT.rglob("test_*.py")):
        print("no tests yet - skipping")
        return 0
    return _run([sys.executable, "-m", "pytest", "-q"])


def _bandit_targets() -> list[str]:
    """Source trees for bandit: src/ plus each app's src/ (tests are not scanned)."""
    targets = ["src"] if (ROOT / "src").is_dir() else []
    targets.extend(
        str(p.relative_to(ROOT)) for p in sorted((ROOT / "apps").glob("*/src")) if p.is_dir()
    )
    return targets


def security(_: list[str]) -> int:
    rc = 0
    if _module_available("bandit"):
        targets = _bandit_targets()
        if targets:
            rc |= _run([sys.executable, "-m", "bandit", "-q", "-r", *targets])
        else:
            print("bandit: no source folders yet")
    else:
        print("NOT RUN: bandit is not installed")
        rc |= 1

    if _module_available("pip_audit"):
        rc |= _run([sys.executable, "-m", "pip_audit"])
    else:
        print("NOT RUN: pip_audit is not installed")
        rc |= 1
    if shutil.which("gitleaks"):
        rc |= _run(["gitleaks", "detect", "--no-banner", "--redact", "--source", "."])
    else:
        print("NOT RUN: gitleaks binary not found (optional but recommended)")
    rc |= secrets([])
    rc |= guard([])
    return rc


def _iter_files(paths: list[str]):
    targets = [Path(p) for p in paths] or [ROOT]
    for t in targets:
        t = t if t.is_absolute() else ROOT / t
        if t.is_file():
            yield t
        elif t.is_dir():
            for f in t.rglob("*"):
                if f.is_file() and not (set(f.relative_to(t).parts) & SKIP_DIRS):
                    yield f


def secrets(paths: list[str]) -> int:
    hits = 0
    for f in _iter_files(paths):
        try:
            if f.stat().st_size > MAX_BYTES:
                continue
            data = f.read_bytes()
        except OSError:
            continue
        if b"\x00" in data[:8192]:
            continue
        text = data.decode("utf-8", errors="replace")
        for name, pat in SECRET_PATTERNS.items():
            if pat.search(text):
                print(f"POSSIBLE SECRET [{name}] in {f}")
                hits += 1
    if hits == 0:
        print("secrets: nothing suspicious found")
    return 1 if hits else 0


def guard(_: list[str]) -> int:
    problems: list[str] = []
    gi = ROOT / ".gitignore"
    if gi.exists():
        for line in gi.read_text(encoding="utf-8", errors="replace").splitlines():
            s = line.strip().lstrip("/")
            if s.startswith(".kiro") and not s.startswith("!"):
                problems.append(f".gitignore line ignores .kiro: {line!r} (can disqualify the submission)")
    if not (ROOT / ".kiro").is_dir():
        problems.append("/.kiro directory missing")
    if not any((ROOT / n).exists() for n in ("LICENSE", "LICENSE.md", "LICENSE.txt")):
        problems.append("LICENSE file missing (open-source license is required)")
    apps = ROOT / "apps"
    if apps.is_dir():
        found = [d for d in apps.iterdir() if d.is_dir()]
        if len(found) < 2:
            problems.append("Skeleton Crew needs two separate app folders under apps/")
    for p in problems:
        print("GUARD:", p)
    if not problems:
        print("guard: ok")
    return 1 if problems else 0


def main(argv: list[str]) -> int:
    cmd = argv[1] if len(argv) > 1 else "all"
    rest = argv[2:]
    table = {"lint": lint, "test": test, "security": security, "secrets": secrets, "guard": guard}
    if cmd == "all":
        rc = 0
        for name in ("lint", "test", "secrets", "guard"):
            print(f"== {name} ==")
            rc |= table[name]([])
        return rc
    if cmd not in table:
        print(__doc__)
        return 2
    return table[cmd](rest)


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
