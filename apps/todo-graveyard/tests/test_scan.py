"""Tests for scan.py (find_todos) and discovery.py (find_files)."""

from __future__ import annotations

from pathlib import Path

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st
from todo_graveyard.discovery import find_files
from todo_graveyard.scan import MAX_MATCHES, find_todos

# ---------------------------------------------------------------------------
# find_todos unit tests
# ---------------------------------------------------------------------------

class TestFindTodos:
    def test_basic_hash_todo(self):
        """# TODO: found."""
        matches = find_todos("# TODO: fix this")
        assert len(matches) == 1
        assert matches[0].tag == "TODO"
        assert matches[0].line_no == 1

    def test_basic_slash_fixme(self):
        """// FIXME found."""
        matches = find_todos("// FIXME: broken")
        assert len(matches) == 1
        assert matches[0].tag == "FIXME"

    def test_hack_in_block_comment(self):
        """/* HACK found."""
        matches = find_todos("/* HACK: workaround */")
        assert len(matches) == 1
        assert matches[0].tag == "HACK"

    def test_xxx_star_prefix(self):
        """* XXX found (block comment continuation)."""
        matches = find_todos("    * XXX: revisit this")
        assert len(matches) == 1
        assert matches[0].tag == "XXX"

    def test_sql_double_dash(self):
        """-- TODO found (SQL comment)."""
        matches = find_todos("-- TODO: improve query")
        assert len(matches) == 1
        assert matches[0].tag == "TODO"

    def test_html_comment(self):
        """<!-- FIXME found."""
        matches = find_todos("<!-- FIXME: update nav -->")
        assert len(matches) == 1
        assert matches[0].tag == "FIXME"

    def test_no_comment_marker_ignored(self):
        """Tag without comment marker is not matched."""
        matches = find_todos("TODO: this is not in a comment")
        assert len(matches) == 0

    def test_multiline_counts_correctly(self):
        """Line numbers are correct across multiple lines."""
        text = "x = 1\n# TODO: fix\ny = 2\n// FIXME: also\n"
        matches = find_todos(text)
        assert len(matches) == 2
        assert matches[0].line_no == 2
        assert matches[1].line_no == 4

    def test_empty_text_returns_empty(self):
        """Empty string returns empty list."""
        assert find_todos("") == []

    def test_case_insensitive(self):
        """Tags are matched case-insensitively and normalised to uppercase."""
        matches = find_todos("# todo: lower case")
        assert len(matches) == 1
        assert matches[0].tag == "TODO"

    def test_match_text_stripped(self):
        """Match.text is stripped."""
        matches = find_todos("    # TODO: spaced    ")
        assert matches[0].text == matches[0].text.strip()

    def test_truncation_at_max(self):
        """Truncates at MAX_MATCHES and does not raise."""
        lines = [f"# TODO: item {i}" for i in range(MAX_MATCHES + 10)]
        text = "\n".join(lines)
        results = find_todos(text)  # must not raise
        assert len(results) == MAX_MATCHES

    def test_semicolon_comment_marker(self):
        """; TODO found (Lisp/ini-style comment)."""
        matches = find_todos("; TODO: revisit")
        assert len(matches) == 1
        assert matches[0].tag == "TODO"


# ---------------------------------------------------------------------------
# Property tests for find_todos
# ---------------------------------------------------------------------------

@given(st.text())
@settings(max_examples=200)
def test_find_todos_never_raises(text):
    """find_todos never raises for arbitrary text."""
    result = find_todos(text)
    assert isinstance(result, list)


@given(st.text())
@settings(max_examples=200)
def test_line_numbers_in_range(text):
    """All returned line_numbers are within [1, line_count]."""
    result = find_todos(text)
    if not result:
        return
    line_count = text.count("\n") + (1 if text else 0)
    for m in result:
        assert 1 <= m.line_no <= line_count


# ---------------------------------------------------------------------------
# find_files discovery tests
# ---------------------------------------------------------------------------

class TestFindFiles:
    def _make_tree(self, base: Path, structure: dict):
        """Recursively create files/dirs from a dict."""
        for name, content in structure.items():
            path = base / name
            if isinstance(content, dict):
                path.mkdir(parents=True, exist_ok=True)
                self._make_tree(path, content)
            else:
                path.parent.mkdir(parents=True, exist_ok=True)
                if isinstance(content, bytes):
                    path.write_bytes(content)
                else:
                    path.write_text(content, encoding="utf-8")

    def test_finds_text_files(self, tmp_path):
        """Returns text files from a simple tree."""
        (tmp_path / "a.py").write_text("# TODO: fix\n")
        (tmp_path / "b.txt").write_text("hello\n")
        found = set(find_files(tmp_path))
        assert tmp_path / "a.py" in found
        assert tmp_path / "b.txt" in found

    def test_skips_node_modules(self, tmp_path):
        """node_modules directory is skipped."""
        nm = tmp_path / "node_modules"
        nm.mkdir()
        (nm / "lib.js").write_text("// TODO: skip me\n")
        found = list(find_files(tmp_path))
        assert not any("node_modules" in str(p) for p in found)

    def test_skips_venv(self, tmp_path):
        """'.venv' and 'venv' directories are skipped."""
        for d in [".venv", "venv"]:
            dpath = tmp_path / d
            dpath.mkdir()
            (dpath / "site.py").write_text("# TODO: skip\n")
        found = list(find_files(tmp_path))
        assert not any(".venv" in str(p) or "/venv/" in str(p) for p in found)

    def test_skips_pycache(self, tmp_path):
        """__pycache__ is skipped."""
        pc = tmp_path / "__pycache__"
        pc.mkdir()
        (pc / "mod.pyc").write_bytes(b"\x00compiled\x00")
        found = list(find_files(tmp_path))
        assert not any("__pycache__" in str(p) for p in found)

    def test_skips_binary_files(self, tmp_path):
        """Files with NUL bytes are skipped."""
        (tmp_path / "binary.bin").write_bytes(b"data\x00data")
        found = list(find_files(tmp_path))
        assert not any("binary.bin" in str(p) for p in found)

    def test_skips_large_files(self, tmp_path):
        """Files > 1 MB are skipped."""
        big = tmp_path / "big.txt"
        big.write_bytes(b"x" * (1024 * 1024 + 1))
        found = list(find_files(tmp_path))
        assert big not in found

    def test_confinement(self, tmp_path):
        """Symlink escaping root is not yielded."""
        outside = tmp_path.parent / "outside_file.txt"
        outside.write_text("secret\n")
        link = tmp_path / "escape.txt"
        try:
            link.symlink_to(outside)
        except (OSError, NotImplementedError):
            pytest.skip("symlinks not supported on this platform")
        found = list(find_files(tmp_path))
        # The symlink should be excluded because confine() rejects it.
        assert link not in found
