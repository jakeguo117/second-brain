"""Unit tests for brain.journal — frontmatter parsing/building, helpers."""

import json
import re
import pytest
from datetime import date

from brain.journal import (
    _build_frontmatter,
    _parse_frontmatter,
    _get_current_week,
    _make_filename,
)


# ---------------------------------------------------------------------------
# _make_filename
# ---------------------------------------------------------------------------

class TestMakeFilename:
    def test_returns_string(self):
        result = _make_filename()
        assert isinstance(result, str)

    def test_matches_expected_format(self):
        result = _make_filename()
        # Format: YYYY-MM-DD_HHMMSS
        assert re.match(r"^\d{4}-\d{2}-\d{2}_\d{6}$", result)


# ---------------------------------------------------------------------------
# _get_current_week
# ---------------------------------------------------------------------------

class TestGetCurrentWeek:
    def test_returns_iso_week_string(self):
        result = _get_current_week()
        assert re.match(r"^\d{4}-W\d{2}$", result)

    def test_matches_todays_week(self):
        today = date.today()
        iso = today.isocalendar()
        expected = f"{iso[0]}-W{iso[1]:02d}"
        assert _get_current_week() == expected


# ---------------------------------------------------------------------------
# _build_frontmatter
# ---------------------------------------------------------------------------

class TestBuildFrontmatter:
    def test_synced_true_produces_true_string(self):
        result = _build_frontmatter([], synced=True)
        assert "synced: true" in result

    def test_synced_false_produces_false_string(self):
        result = _build_frontmatter([], synced=False)
        assert "synced: false" in result

    def test_starts_and_ends_with_delimiters(self):
        result = _build_frontmatter([], synced=True)
        assert result.startswith("---\n")
        assert "\n---\n" in result

    def test_tags_serialized_as_json_array(self):
        result = _build_frontmatter(["python", "testing"], synced=True)
        assert 'tags: ["python", "testing"]' in result

    def test_empty_tags_serialized_as_empty_array(self):
        result = _build_frontmatter([], synced=False)
        assert "tags: []" in result

    def test_contains_date_field(self):
        result = _build_frontmatter([], synced=True)
        assert "date: " in result

    def test_ends_with_double_newline_after_closing_delimiter(self):
        result = _build_frontmatter([], synced=True)
        assert result.endswith("---\n\n")


# ---------------------------------------------------------------------------
# _parse_frontmatter
# ---------------------------------------------------------------------------

class TestParseFrontmatter:
    def _make_entry(self, tags=None, synced=True, body="This is the body."):
        """Helper to build a complete frontmatter document."""
        fm = _build_frontmatter(tags or [], synced=synced)
        return fm + body

    def test_parses_synced_true(self):
        content = self._make_entry(synced=True)
        meta, body = _parse_frontmatter(content)
        assert meta["synced"] is True

    def test_parses_synced_false(self):
        content = self._make_entry(synced=False)
        meta, body = _parse_frontmatter(content)
        assert meta["synced"] is False

    def test_parses_tags_as_list(self):
        content = self._make_entry(tags=["python", "testing"])
        meta, body = _parse_frontmatter(content)
        assert meta["tags"] == ["python", "testing"]

    def test_parses_empty_tags(self):
        content = self._make_entry(tags=[])
        meta, body = _parse_frontmatter(content)
        assert meta["tags"] == []

    def test_body_extracted_correctly(self):
        content = self._make_entry(body="Hello world content.")
        meta, body = _parse_frontmatter(content)
        assert body == "Hello world content."

    def test_body_containing_triple_dash_does_not_break(self):
        # The body itself contains "---" which should NOT be treated as closing delimiter
        body_text = "Some text\n---\nMore text after dashes"
        content = self._make_entry(body=body_text)
        meta, body = _parse_frontmatter(content)
        assert "---" in body

    def test_body_containing_synced_string_does_not_pollute_metadata(self):
        # Body that happens to contain "synced: false" should not override metadata
        body_text = "Remember to keep synced: false entries clean."
        content = self._make_entry(synced=True, body=body_text)
        meta, body = _parse_frontmatter(content)
        assert meta["synced"] is True
        assert "synced: false" in body

    def test_no_frontmatter_returns_empty_dict_and_full_content(self):
        content = "Just plain content with no frontmatter."
        meta, body = _parse_frontmatter(content)
        assert meta == {}
        assert body == content

    def test_date_field_is_parsed_as_string(self):
        content = self._make_entry()
        meta, _ = _parse_frontmatter(content)
        assert isinstance(meta.get("date"), str)
        assert "T" in meta["date"]  # ISO format contains T

    def test_roundtrip_build_then_parse(self):
        tags = ["a", "b", "c"]
        original_body = "My journal thought."
        fm = _build_frontmatter(tags, synced=False)
        content = fm + original_body
        meta, body = _parse_frontmatter(content)
        assert meta["synced"] is False
        assert meta["tags"] == tags
        assert body == original_body
