"""Unit tests for brain.config — validators, load/save, _write_file."""

import json
import stat
import pytest
from pathlib import Path

import brain.config as config_mod
from brain.config import (
    validate_text,
    validate_tags,
    validate_url,
    validate_week,
    load_config,
    save_config,
    _write_file,
    BrainConfig,
    MAX_TEXT_LENGTH,
    MAX_TAG_COUNT,
    MAX_TAG_LENGTH,
)


# ---------------------------------------------------------------------------
# validate_text
# ---------------------------------------------------------------------------

class TestValidateText:
    def test_valid_text_passes(self):
        validate_text("Hello world")  # must not raise

    def test_empty_string_raises(self):
        with pytest.raises(ValueError, match="cannot be empty"):
            validate_text("")

    def test_whitespace_only_raises(self):
        with pytest.raises(ValueError, match="cannot be empty"):
            validate_text("   \t\n  ")

    def test_exactly_max_length_passes(self):
        validate_text("a" * MAX_TEXT_LENGTH)

    def test_exceeds_max_length_raises(self):
        with pytest.raises(ValueError, match="too long"):
            validate_text("a" * (MAX_TEXT_LENGTH + 1))

    def test_custom_label_appears_in_error(self):
        with pytest.raises(ValueError, match="Journal entry cannot be empty"):
            validate_text("", label="Journal entry")

    def test_unicode_text_passes(self):
        validate_text("こんにちは世界 — emoji 🚀")

    def test_leading_trailing_whitespace_not_counted_for_emptiness(self):
        # "  a  " stripped is "a" — should pass
        validate_text("  a  ")

    def test_leading_trailing_whitespace_length_uses_stripped(self):
        # A string padded with spaces whose STRIPPED length is MAX_TEXT_LENGTH + 1 must raise.
        # The extra spaces are stripped first, so it's the stripped length that matters.
        padded = "  " + ("a" * (MAX_TEXT_LENGTH + 1)) + "  "
        with pytest.raises(ValueError, match="too long"):
            validate_text(padded)

    def test_stripped_exactly_max_passes(self):
        validate_text(" " + "a" * MAX_TEXT_LENGTH + " ")

    def test_stripped_over_max_raises(self):
        with pytest.raises(ValueError, match="too long"):
            validate_text("a" * (MAX_TEXT_LENGTH + 1))


# ---------------------------------------------------------------------------
# validate_tags
# ---------------------------------------------------------------------------

class TestValidateTags:
    def test_none_returns_empty_list(self):
        assert validate_tags(None) == []

    def test_empty_list_returns_empty_list(self):
        assert validate_tags([]) == []

    def test_valid_tags_returned(self):
        result = validate_tags(["python", "coding"])
        assert result == ["python", "coding"]

    def test_strips_whitespace_from_tags(self):
        result = validate_tags(["  python  ", " coding "])
        assert result == ["python", "coding"]

    def test_empty_string_tags_are_skipped(self):
        result = validate_tags(["python", "  ", "", "coding"])
        assert result == ["python", "coding"]

    def test_too_many_tags_raises(self):
        tags = [f"tag{i}" for i in range(MAX_TAG_COUNT + 1)]
        with pytest.raises(ValueError, match="Too many tags"):
            validate_tags(tags)

    def test_exactly_max_tags_passes(self):
        tags = [f"tag{i}" for i in range(MAX_TAG_COUNT)]
        result = validate_tags(tags)
        assert len(result) == MAX_TAG_COUNT

    def test_tag_too_long_raises(self):
        long_tag = "a" * (MAX_TAG_LENGTH + 1)
        with pytest.raises(ValueError, match="too long"):
            validate_tags([long_tag])

    def test_tag_exactly_max_length_passes(self):
        tag = "a" * MAX_TAG_LENGTH
        result = validate_tags([tag])
        assert result == [tag]

    def test_mixed_valid_and_whitespace_tags(self):
        result = validate_tags(["  ", "valid", "  also-valid  "])
        assert result == ["valid", "also-valid"]


# ---------------------------------------------------------------------------
# validate_url
# ---------------------------------------------------------------------------

class TestValidateUrl:
    def test_valid_https_passes(self):
        validate_url("https://example.com/article")

    def test_valid_http_passes(self):
        validate_url("http://example.com")

    def test_file_scheme_raises(self):
        with pytest.raises(ValueError, match="Invalid URL scheme"):
            validate_url("file:///etc/passwd")

    def test_no_scheme_raises(self):
        with pytest.raises(ValueError, match="Invalid URL scheme"):
            validate_url("example.com/article")

    def test_ftp_scheme_raises(self):
        with pytest.raises(ValueError, match="Invalid URL scheme"):
            validate_url("ftp://example.com")

    def test_javascript_scheme_raises(self):
        with pytest.raises(ValueError, match="Invalid URL scheme"):
            validate_url("javascript:alert(1)")

    def test_https_no_host_raises(self):
        with pytest.raises(ValueError, match="valid hostname"):
            validate_url("https://")

    def test_youtube_url_passes(self):
        validate_url("https://www.youtube.com/watch?v=dQw4w9WgXcQ")

    def test_youtu_be_passes(self):
        validate_url("https://youtu.be/dQw4w9WgXcQ")

    def test_url_with_path_and_query_passes(self):
        validate_url("https://example.com/path?foo=bar&baz=qux")


# ---------------------------------------------------------------------------
# validate_week
# ---------------------------------------------------------------------------

class TestValidateWeek:
    def test_valid_week_passes(self):
        validate_week("2026-W11")

    def test_valid_week_single_digit_padded_passes(self):
        validate_week("2026-W01")

    def test_missing_w_prefix_raises(self):
        with pytest.raises(ValueError, match="Invalid week format"):
            validate_week("2026-11")

    def test_lowercase_w_raises(self):
        with pytest.raises(ValueError, match="Invalid week format"):
            validate_week("2026-w11")

    def test_path_traversal_attempt_raises(self):
        with pytest.raises(ValueError, match="Invalid week format"):
            validate_week("../../etc/passwd")

    def test_extra_characters_raises(self):
        with pytest.raises(ValueError, match="Invalid week format"):
            validate_week("2026-W11-extra")

    def test_empty_string_raises(self):
        with pytest.raises(ValueError, match="Invalid week format"):
            validate_week("")

    def test_only_year_raises(self):
        with pytest.raises(ValueError, match="Invalid week format"):
            validate_week("2026")


# ---------------------------------------------------------------------------
# load_config
# ---------------------------------------------------------------------------

class TestLoadConfig:
    def test_missing_file_raises_file_not_found(self, tmp_path, monkeypatch):
        monkeypatch.setattr(config_mod, "CONFIG_PATH", tmp_path / "nonexistent.json")
        with pytest.raises(FileNotFoundError, match="brain setup"):
            load_config()

    def test_malformed_json_raises_json_decode_error(self, tmp_path, monkeypatch):
        cfg = tmp_path / "config.json"
        cfg.write_text("{ not valid json }")
        monkeypatch.setattr(config_mod, "CONFIG_PATH", cfg)
        with pytest.raises(Exception):  # json.JSONDecodeError is a subclass of ValueError
            load_config()

    def test_missing_key_raises_value_error(self, tmp_path, monkeypatch):
        cfg = tmp_path / "config.json"
        cfg.write_text(json.dumps({"journal_notebook_id": "abc"}))
        monkeypatch.setattr(config_mod, "CONFIG_PATH", cfg)
        with pytest.raises(ValueError, match="Malformed config"):
            load_config()

    def test_valid_config_returns_brain_config(self, tmp_path, monkeypatch, config_data):
        cfg = tmp_path / "config.json"
        cfg.write_text(json.dumps(config_data))
        monkeypatch.setattr(config_mod, "CONFIG_PATH", cfg)
        result = load_config()
        assert result.journal_notebook_id == config_data["journal_notebook_id"]
        assert result.lessons_notebook_id == config_data["lessons_notebook_id"]
        assert result.library_notebook_id == config_data["library_notebook_id"]

    def test_all_three_keys_must_be_present(self, tmp_path, monkeypatch):
        cfg = tmp_path / "config.json"
        cfg.write_text(json.dumps({
            "journal_notebook_id": "a",
            "lessons_notebook_id": "b",
            # missing library_notebook_id
        }))
        monkeypatch.setattr(config_mod, "CONFIG_PATH", cfg)
        with pytest.raises(ValueError, match="Malformed config"):
            load_config()


# ---------------------------------------------------------------------------
# save_config
# ---------------------------------------------------------------------------

class TestSaveConfig:
    def test_writes_json_to_config_path(self, tmp_path, monkeypatch):
        cfg_path = tmp_path / "config.json"
        monkeypatch.setattr(config_mod, "CONFIG_PATH", cfg_path)
        config = BrainConfig(
            journal_notebook_id="jid",
            lessons_notebook_id="lid",
            library_notebook_id="brid",
        )
        save_config(config)
        data = json.loads(cfg_path.read_text())
        assert data["journal_notebook_id"] == "jid"
        assert data["lessons_notebook_id"] == "lid"
        assert data["library_notebook_id"] == "brid"

    def test_sets_restricted_permissions(self, tmp_path, monkeypatch):
        cfg_path = tmp_path / "config.json"
        monkeypatch.setattr(config_mod, "CONFIG_PATH", cfg_path)
        config = BrainConfig(
            journal_notebook_id="jid",
            lessons_notebook_id="lid",
            library_notebook_id="brid",
        )
        save_config(config)
        file_mode = stat.S_IMODE(cfg_path.stat().st_mode)
        assert file_mode == 0o600

    def test_round_trip_load_after_save(self, tmp_path, monkeypatch):
        cfg_path = tmp_path / "config.json"
        monkeypatch.setattr(config_mod, "CONFIG_PATH", cfg_path)
        original = BrainConfig(
            journal_notebook_id="j123",
            lessons_notebook_id="l456",
            library_notebook_id="b789",
        )
        save_config(original)
        loaded = load_config()
        assert loaded == original


# ---------------------------------------------------------------------------
# _write_file
# ---------------------------------------------------------------------------

class TestWriteFile:
    def test_writes_content_to_path(self, tmp_path):
        path = tmp_path / "test.md"
        _write_file(path, "hello world")
        assert path.read_text() == "hello world"

    def test_sets_owner_only_permissions(self, tmp_path):
        path = tmp_path / "test.md"
        _write_file(path, "content")
        file_mode = stat.S_IMODE(path.stat().st_mode)
        assert file_mode == 0o600

    def test_overwrites_existing_file(self, tmp_path):
        path = tmp_path / "test.md"
        _write_file(path, "first")
        _write_file(path, "second")
        assert path.read_text() == "second"

    def test_unicode_content_written_correctly(self, tmp_path):
        path = tmp_path / "unicode.md"
        content = "日本語テスト — emoji 🎯"
        _write_file(path, content)
        assert path.read_text() == content
