"""Tests for PyPI and OSV sources."""

from __future__ import annotations

from pathlib import Path

from necropip.sources import fetch_osv, fetch_pypi

from rotkit.safe_io import FakeHttp


class TestFetchPyPI:
    """Tests for PyPI fetcher."""

    def test_fetch_pypi_fresh_package(self) -> None:
        """Fetch info for fresh package."""
        fixture_path = Path(__file__).parent / "fixtures" / "fresh_package.json"
        fixture_data = fixture_path.read_text()

        http = FakeHttp({"https://pypi.org/pypi/requests/json": fixture_data.encode()})
        info = fetch_pypi(http, "requests")

        assert info.latest_version == "2.31.0"
        assert info.months_since_release is not None
        assert info.is_inactive is False
        assert info.is_yanked is False
        http.close()

    def test_fetch_pypi_abandoned_package(self) -> None:
        """Fetch info for abandoned package."""
        fixture_path = Path(__file__).parent / "fixtures" / "abandoned_package.json"
        fixture_data = fixture_path.read_text()

        http = FakeHttp({"https://pypi.org/pypi/nose/json": fixture_data.encode()})
        info = fetch_pypi(http, "nose")

        assert info.is_inactive is True
        assert info.months_since_release is not None
        assert info.months_since_release > 60  # Very old
        http.close()

    def test_fetch_pypi_yanked_version(self) -> None:
        """Fetch info for package with yanked version."""
        fixture_path = Path(__file__).parent / "fixtures" / "yanked_version.json"
        fixture_data = fixture_path.read_text()

        http = FakeHttp({"https://pypi.org/pypi/somepackage/json": fixture_data.encode()})
        info = fetch_pypi(http, "somepackage", pinned_version="1.5.1")

        assert info.is_yanked is True
        http.close()

    def test_fetch_pypi_error_returns_defaults(self) -> None:
        """Network error returns defaults."""
        http = FakeHttp({})
        info = fetch_pypi(http, "nonexistent")

        assert info.latest_version is None
        assert info.months_since_release is None
        assert info.is_inactive is False
        assert info.is_yanked is False
        http.close()


class TestFetchOSV:
    """Tests for OSV fetcher."""

    def test_fetch_osv_error_returns_zero(self) -> None:
        """Network error returns 0 vulnerabilities."""
        http = FakeHttp({})
        info = fetch_osv(http, "requests", "2.28.1")

        assert info.vulnerability_count == 0
        http.close()
