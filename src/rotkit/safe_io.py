"""Safe I/O: path confinement, file iteration, git subprocess (argv-only, no shell), HTTP."""

from __future__ import annotations

import json as json_module
import os
import subprocess  # nosec B404
from collections.abc import Iterable
from pathlib import Path
from typing import Any

import httpx

# HTTP limits
HTTP_TIMEOUT = 10
HTTP_MAX_BODY = 5 * 1024 * 1024  # 5 MB
HTTP_MAX_REQUESTS = 200
FILE_MAX_BYTES = 1024 * 1024  # 1 MB


def confine(root: Path, candidate: str | Path) -> Path | None:
    """Resolve and confine a path to root.

    Symlinks leaving root are skipped. Returns None if the path would escape.

    Args:
        root: Scan root.
        candidate: Relative or absolute path.

    Returns:
        Resolved absolute Path or None if outside root or if the candidate is
        not a valid path (e.g. it embeds a NUL byte).
    """
    root = root.resolve()

    # Reject embedded NUL bytes explicitly: POSIX realpath() raises ValueError
    # while Windows may accept them silently, so normalise the behaviour here.
    if "\x00" in os.fspath(candidate):
        return None

    try:
        if isinstance(candidate, str):
            candidate = Path(candidate)

        # Reject absolute paths outside root.
        if candidate.is_absolute():
            resolved = candidate.resolve()
        else:
            resolved = (root / candidate).resolve()

        # Check if resolved path is under root (strict containment).
        try:
            resolved.relative_to(root)
        except ValueError:
            return None

        # Check for symlinks that would escape.
        # Walk the resolved path and verify no symlink escapes root.
        p = resolved
        while p != root:
            if p.is_symlink():
                target = p.resolve()
                try:
                    target.relative_to(root)
                except ValueError:
                    return None
            p = p.parent

        return resolved
    except (OSError, RuntimeError, ValueError):
        # POSIX raises ValueError for paths with embedded NUL bytes while
        # Windows raises OSError; either way the path is not usable.
        return None


def iter_text_files(root: Path) -> Iterable[Path]:
    """Iterate text files in root, respecting confinement and size limits.

    Args:
        root: Scan root.

    Yields:
        Paths to files < 1 MB without NUL bytes in the first 8 KB.
    """
    root = root.resolve()
    for f in root.rglob("*"):
        if not f.is_file():
            continue
        try:
            size = f.stat().st_size
            if size > FILE_MAX_BYTES:
                continue

            # Check for binary content (NUL byte in first 8 KB).
            with open(f, "rb") as fh:
                chunk = fh.read(8192)
                if b"\x00" in chunk:
                    continue

            # Verify it's confined (redundant, but defensive).
            if confine(root, f.relative_to(root)) is None:
                continue

            yield f
        except (OSError, ValueError):
            continue


def run_git(args: list[str], cwd: Path) -> str:
    """Run a git command with strict safety.

    Args:
        args: Argument list (no shell), must start with 'git'.
        cwd: Working directory.

    Returns:
        stdout text.

    Raises:
        subprocess.CalledProcessError if exit code is nonzero.
    """
    if not args or args[0] != "git":
        raise ValueError("args must start with 'git'")

    # argv is validated above (must start with "git"), no shell, fixed timeout.
    result = subprocess.run(  # nosec B603
        args,
        cwd=cwd,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
        timeout=30,
    )
    if result.returncode != 0:
        raise subprocess.CalledProcessError(result.returncode, args, result.stdout, result.stderr)
    return result.stdout


class RealHttp:
    """HTTP client with limits and allowlist enforcement."""

    def __init__(self, allowlist: list[str] | None = None):
        """Initialize with optional host allowlist.

        Args:
            allowlist: List of allowed hostnames (e.g., ['pypi.org']).
        """
        self.allowlist = set(allowlist or [])
        self.request_count = 0
        self.client = httpx.Client(follow_redirects=False)

    def get(self, url: str, timeout: int = HTTP_TIMEOUT) -> bytes:
        """GET with safety checks.

        Args:
            url: HTTPS URL.
            timeout: Timeout in seconds.

        Returns:
            Response body.

        Raises:
            ValueError if URL is not HTTPS, host not in allowlist, or limits exceeded.
            httpx.RequestError on network error.
        """
        if self.request_count >= HTTP_MAX_REQUESTS:
            raise ValueError(f"HTTP request limit ({HTTP_MAX_REQUESTS}) exceeded")

        # Parse and validate URL.
        try:
            parsed = httpx.URL(url)
        except Exception as e:
            raise ValueError(f"Invalid URL: {url}") from e

        if parsed.scheme != "https":
            raise ValueError(f"Only HTTPS allowed, got {parsed.scheme}")

        host = parsed.host
        if self.allowlist and host not in self.allowlist:
            raise ValueError(f"Host {host} not in allowlist: {self.allowlist}")

        # Perform request with size limit.
        try:
            self.request_count += 1
            response = self.client.get(url, timeout=timeout, follow_redirects=False)
            response.raise_for_status()

            # Check size before reading.
            content_length = response.headers.get("content-length")
            if content_length and int(content_length) > HTTP_MAX_BODY:
                raise ValueError(f"Response too large: {content_length} bytes")

            body = response.read()
            if len(body) > HTTP_MAX_BODY:
                raise ValueError(f"Response too large: {len(body)} bytes")

            return body
        except httpx.RedirectLoop as e:
            raise ValueError("Redirect to different host not allowed") from e

    def close(self) -> None:
        """Close the HTTP client."""
        self.client.close()


class FakeHttp:
    """Fake HTTP client for testing."""

    def __init__(self, responses: dict[str, bytes | dict[str, Any] | None] | None = None):
        """Initialize with mocked responses.

        Args:
            responses: Mapping of URL -> bytes | dict (auto-JSON) | None (404).
        """
        self.responses = responses or {}

    def get(self, url: str, timeout: int = HTTP_TIMEOUT) -> bytes:
        """Get mocked response.

        Args:
            url: URL.
            timeout: Ignored.

        Returns:
            Response body.

        Raises:
            ValueError if URL not in responses.
        """
        if url not in self.responses:
            raise ValueError(f"FakeHttp: URL not mocked: {url}")

        body = self.responses[url]
        if body is None:
            raise ValueError(f"FakeHttp: 404 for {url}")
        if isinstance(body, dict):
            return json_module.dumps(body).encode()
        return body

    def close(self) -> None:
        """No-op."""
        pass
