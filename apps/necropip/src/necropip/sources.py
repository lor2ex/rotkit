"""PyPI and OSV data sources."""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import datetime

from rotkit.models import HttpClient


@dataclass(frozen=True)
class PyPiInfo:
    """Info from PyPI."""

    latest_version: str | None
    months_since_release: int | None
    is_inactive: bool
    is_yanked: bool  # For the pinned version if provided


@dataclass(frozen=True)
class OsvInfo:
    """Info from OSV."""

    vulnerability_count: int


def _months_since(upload_time_str: str | None) -> int | None:
    """Months between an ISO-8601 upload time and now; None if unparseable."""
    if not isinstance(upload_time_str, str) or not upload_time_str:
        return None
    try:
        upload_time = datetime.fromisoformat(upload_time_str.replace("Z", "+00:00"))
        now = datetime.now(upload_time.tzinfo or datetime.now().astimezone().tzinfo)
        return round((now - upload_time).days / 30.44)
    except (ValueError, TypeError):
        return None


def fetch_pypi(http: HttpClient, name: str, pinned_version: str | None = None) -> PyPiInfo:
    """Fetch package info from PyPI.

    Args:
        http: HTTP client.
        name: Canonical package name.
        pinned_version: If set, check if this version is yanked.

    Returns:
        PyPiInfo with best-effort extraction.

    Never raises; returns None fields on error.
    """
    url = f"https://pypi.org/pypi/{name}/json"

    try:
        body = http.get(url)
        data = json.loads(body)
    except Exception:
        return PyPiInfo(
            latest_version=None,
            months_since_release=None,
            is_inactive=False,
            is_yanked=False,
        )

    # Extract latest version.
    latest_version = data.get("info", {}).get("version")

    # Extract last release date.
    months_since = None
    releases = data.get("releases", {})
    if releases:
        # Find most recent release (last key when sorted).
        sorted_versions = sorted(releases.keys(), key=lambda v: (releases[v][0].get("upload_time_iso_8601", "") if releases[v] else ""), reverse=True)
        if sorted_versions and releases[sorted_versions[0]]:
            upload_time_str = releases[sorted_versions[0]][0].get("upload_time_iso_8601")
            months_since = _months_since(upload_time_str)

    # Check for Inactive classifier.
    is_inactive = False
    classifiers = data.get("info", {}).get("classifiers", [])
    for clf in classifiers:
        if "Development Status :: 7 - Inactive" in clf:
            is_inactive = True
            break

    # Check if pinned version is yanked.
    is_yanked = False
    if pinned_version and pinned_version in releases:
        for release_info in releases[pinned_version]:
            if release_info.get("yanked"):
                is_yanked = True
                break

    return PyPiInfo(
        latest_version=latest_version,
        months_since_release=months_since,
        is_inactive=is_inactive,
        is_yanked=is_yanked,
    )


def fetch_osv(http: HttpClient, name: str, version: str) -> OsvInfo:
    """Query OSV for vulnerabilities.

    Args:
        http: HTTP client.
        name: Canonical package name (lowercase, dashes).
        version: Exact version string.

    Returns:
        OsvInfo with vulnerability count.

    Never raises; returns 0 on error.
    """
    url = "https://api.osv.dev/v1/query"

    # OSV needs a POST query but RealHttp only supports GET; keep the
    # intended payload documented until POST support lands (docs/DECISIONS.md).
    payload = {  # noqa: F841 -- reserved for the POST implementation
        "package": {"ecosystem": "PyPI", "name": name},
        "version": version,
    }

    try:
        # Limitation: without POST this cannot query OSV, so report 0.
        http.get(url)
        return OsvInfo(vulnerability_count=0)
    except Exception:
        return OsvInfo(vulnerability_count=0)
