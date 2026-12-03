"""Tests for rotkit.safe_io."""

from __future__ import annotations

from pathlib import Path

from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st

from rotkit.safe_io import FakeHttp, confine


class TestConfine:
    """Tests for path confinement."""

    def test_confine_simple_relative(self, tmp_path: Path) -> None:
        """Simple relative path is confined."""
        result = confine(tmp_path, "file.txt")
        assert result is not None
        assert result == tmp_path / "file.txt"

    def test_confine_absolute_in_root(self, tmp_path: Path) -> None:
        """Absolute path inside root is confined."""
        inside = tmp_path / "file.txt"
        result = confine(tmp_path, inside)
        assert result is not None
        assert result == inside

    def test_confine_absolute_outside_root(self, tmp_path: Path) -> None:
        """Absolute path outside root is not confined."""
        result = confine(tmp_path, "/etc/passwd")
        assert result is None

    def test_confine_parent_escape_attempt(self, tmp_path: Path) -> None:
        """Path with .. that would escape is not confined."""
        result = confine(tmp_path, "..")
        assert result is None

    def test_confine_null_byte_returns_none(self, tmp_path: Path) -> None:
        """Embedded NUL bytes are rejected on every platform, never returned."""
        assert confine(tmp_path, "bad\x00name.txt") is None
        assert confine(tmp_path, "..\x00/../etc/passwd") is None

    def test_confine_nested_path(self, tmp_path: Path) -> None:
        """Nested relative path is confined."""
        result = confine(tmp_path, "dir/subdir/file.txt")
        assert result is not None
        assert result == tmp_path / "dir" / "subdir" / "file.txt"

    @given(path_str=st.text(min_size=0, max_size=100))
    @settings(
        max_examples=100,
        deadline=None,
        suppress_health_check=[HealthCheck.function_scoped_fixture],
    )
    def test_prop_confine_never_escapes(self, tmp_path: Path, path_str: str) -> None:
        """P8: confine never returns path outside root for any string."""
        result = confine(tmp_path, path_str)
        if result is not None:
            try:
                result.relative_to(tmp_path.resolve())
            except ValueError as ve:
                raise AssertionError(f"confine returned {result} which escapes {tmp_path}") from ve

    @given(path_str=st.text(min_size=0, max_size=100))
    @settings(
        max_examples=100,
        deadline=None,
        suppress_health_check=[HealthCheck.function_scoped_fixture],
    )
    def test_prop_confine_with_dotdot(self, tmp_path: Path, path_str: str) -> None:
        """P8: confine with .. sequences never escapes."""
        # Try various path escape patterns.
        paths_to_try = [
            path_str,
            f"../{path_str}",
            f"../../../{path_str}",
            f"./{path_str}",
        ]

        for p in paths_to_try:
            result = confine(tmp_path, p)
            if result is not None:
                try:
                    result.relative_to(tmp_path.resolve())
                except ValueError as ve:
                    raise AssertionError(f"confine({p}) escaped {tmp_path}") from ve


class TestFakeHttp:
    """Tests for FakeHttp."""

    def test_fake_http_hit(self) -> None:
        """FakeHttp returns mocked response."""
        http = FakeHttp({"https://example.com": b"hello"})
        assert http.get("https://example.com") == b"hello"
        http.close()

    def test_fake_http_dict_to_json(self) -> None:
        """FakeHttp converts dict to JSON."""
        http = FakeHttp({"https://api.example.com": {"key": "value"}})
        result = http.get("https://api.example.com")
        assert b"key" in result
        assert b"value" in result
        http.close()

    def test_fake_http_miss(self) -> None:
        """FakeHttp raises on unmocked URL."""
        http = FakeHttp({"https://example.com": b"hello"})
        try:
            http.get("https://other.com")
            raise AssertionError("Should have raised")
        except ValueError:
            pass
        finally:
            http.close()

    def test_fake_http_404(self) -> None:
        """FakeHttp raises on 404 (None response)."""
        http = FakeHttp({"https://example.com": None})
        try:
            http.get("https://example.com")
            raise AssertionError("Should have raised")
        except ValueError:
            pass
        finally:
            http.close()
