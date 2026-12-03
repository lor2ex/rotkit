"""Tests for necropip parser."""

from __future__ import annotations

from hypothesis import given, settings
from hypothesis import strategies as st
from necropip.parse import (
    CANONICAL_NAME_REGEX,
    canonicalize_name,
    parse_requirements,
)


class TestCanonicalizeName:
    """Tests for name canonicalization."""

    def test_lowercase(self) -> None:
        """Names are lowercased."""
        assert canonicalize_name("Django") == "django"
        assert canonicalize_name("REQUESTS") == "requests"

    def test_normalize_separators(self) -> None:
        """Dashes, dots, underscores are normalized to dash."""
        assert canonicalize_name("Twisted-lib") == "twisted-lib"
        assert canonicalize_name("zope.interface") == "zope-interface"
        assert canonicalize_name("some_package") == "some-package"

    def test_multiple_separators(self) -> None:
        """Multiple separators collapse."""
        assert canonicalize_name("some---package") == "some-package"
        assert canonicalize_name("some._-package") == "some-package"


class TestParseRequirements:
    """Tests for requirements parsing."""

    def test_simple_requirement(self) -> None:
        """Simple package name parses."""
        deps, warns = parse_requirements("requests")
        assert len(deps) == 1
        assert deps[0].name == "requests"
        assert deps[0].specifier == ""
        assert deps[0].pinned_version is None

    def test_requirement_with_specifier(self) -> None:
        """Specifier is captured."""
        deps, warns = parse_requirements("django>=3.0,<4.0")
        assert len(deps) == 1
        assert deps[0].name == "django"
        assert "3.0" in deps[0].specifier
        assert deps[0].pinned_version is None

    def test_pinned_version(self) -> None:
        """Pinned with == captures version."""
        deps, warns = parse_requirements("requests==2.28.1")
        assert len(deps) == 1
        assert deps[0].pinned_version == "2.28.1"

    def test_blank_lines_skipped(self) -> None:
        """Blank lines are skipped."""
        text = """
requests
  
django
"""
        deps, warns = parse_requirements(text)
        assert len(deps) == 2

    def test_comments_skipped(self) -> None:
        """Comments are skipped."""
        text = """# This is a comment
requests
# Another comment
django
"""
        deps, warns = parse_requirements(text)
        assert len(deps) == 2

    def test_options_warned(self) -> None:
        """Options like -r are warned."""
        text = """-r other.txt
requests
"""
        deps, warns = parse_requirements(text)
        assert len(deps) == 1
        assert any("option" in w.lower() or "flag" in w.lower() for w in warns)

    def test_invalid_requirement_warned(self) -> None:
        """Invalid requirements are warned, not raised."""
        text = "invalid @ @@@ @@@ syntax"
        deps, warns = parse_requirements(text)
        assert len(deps) == 0
        assert len(warns) > 0

    def test_max_deps_truncated(self) -> None:
        """More than MAX_DEPS are truncated with warning."""
        lines = [f"pkg{i}" for i in range(250)]
        text = "\n".join(lines)
        deps, warns = parse_requirements(text)
        assert len(deps) == 200
        assert any("limit" in w.lower() for w in warns)

    @given(text=st.text())
    @settings(max_examples=100, deadline=None)
    def test_prop_parser_never_raises(self, text: str) -> None:
        """Parser never raises for arbitrary text."""
        try:
            deps, warns = parse_requirements(text)
            # Should always succeed.
            assert isinstance(deps, list)
            assert isinstance(warns, list)
            assert all(isinstance(d.name, str) for d in deps)
        except Exception as e:
            raise AssertionError(f"Parser raised: {e}") from e

    @given(text=st.text())
    @settings(max_examples=100, deadline=None)
    def test_prop_all_names_valid(self, text: str) -> None:
        """All parsed names match canonical regex."""
        deps, warns = parse_requirements(text)
        for dep in deps:
            assert CANONICAL_NAME_REGEX.match(dep.name), f"Invalid name: {dep.name}"

    def test_prop_max_deps_honored(self) -> None:
        """At most 200 deps returned."""
        lines = [f"pkg{i}" for i in range(500)]
        text = "\n".join(lines)
        deps, warns = parse_requirements(text)
        assert len(deps) <= 200
