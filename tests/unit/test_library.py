"""Unit tests for brain.library — _detect_type, _load_index, _save_index."""

import json
import stat
import pytest
from pathlib import Path

import brain.library as library_mod
from brain.library import _detect_type, _load_index, _save_index


# ---------------------------------------------------------------------------
# _detect_type
# ---------------------------------------------------------------------------

class TestDetectType:
    def test_youtube_com_returns_youtube(self):
        assert _detect_type("https://www.youtube.com/watch?v=abc") == "youtube"

    def test_youtu_be_returns_youtube(self):
        assert _detect_type("https://youtu.be/dQw4w9WgXcQ") == "youtube"

    def test_youtube_with_path_returns_youtube(self):
        assert _detect_type("https://youtube.com/shorts/abc123") == "youtube"

    def test_regular_article_returns_article(self):
        assert _detect_type("https://example.com/article") == "article"

    def test_github_url_returns_article(self):
        assert _detect_type("https://github.com/user/repo") == "article"

    def test_http_returns_article(self):
        assert _detect_type("http://example.com/post") == "article"


# ---------------------------------------------------------------------------
# _load_index
# ---------------------------------------------------------------------------

class TestLoadIndex:
    def test_missing_file_returns_empty_list(self, tmp_path, monkeypatch):
        monkeypatch.setattr(library_mod, "CONTENT_INDEX", tmp_path / "index.json")
        assert _load_index() == []

    def test_valid_index_returned(self, tmp_path, monkeypatch):
        idx = tmp_path / "index.json"
        entries = [{"url": "https://example.com", "type": "article", "synced": True}]
        idx.write_text(json.dumps(entries))
        monkeypatch.setattr(library_mod, "CONTENT_INDEX", idx)
        result = _load_index()
        assert result == entries

    def test_corrupt_json_returns_empty_list(self, tmp_path, monkeypatch):
        idx = tmp_path / "index.json"
        idx.write_text("{ not valid }")
        monkeypatch.setattr(library_mod, "CONTENT_INDEX", idx)
        result = _load_index()
        assert result == []

    def test_corrupt_json_creates_backup(self, tmp_path, monkeypatch):
        idx = tmp_path / "index.json"
        idx.write_text("{ not valid }")
        monkeypatch.setattr(library_mod, "CONTENT_INDEX", idx)
        _load_index()
        backup = tmp_path / "index.json.bak"
        assert backup.exists()

    def test_non_list_json_returns_empty_list(self, tmp_path, monkeypatch):
        idx = tmp_path / "index.json"
        idx.write_text(json.dumps({"key": "value"}))  # dict, not list
        monkeypatch.setattr(library_mod, "CONTENT_INDEX", idx)
        result = _load_index()
        assert result == []

    def test_empty_list_json_returns_empty_list(self, tmp_path, monkeypatch):
        idx = tmp_path / "index.json"
        idx.write_text("[]")
        monkeypatch.setattr(library_mod, "CONTENT_INDEX", idx)
        result = _load_index()
        assert result == []

    def test_unicode_content_loaded_correctly(self, tmp_path, monkeypatch):
        idx = tmp_path / "index.json"
        entries = [{"url": "https://example.jp/記事", "type": "article", "synced": True}]
        idx.write_text(json.dumps(entries, ensure_ascii=False))
        monkeypatch.setattr(library_mod, "CONTENT_INDEX", idx)
        result = _load_index()
        assert result[0]["url"] == "https://example.jp/記事"


# ---------------------------------------------------------------------------
# _save_index
# ---------------------------------------------------------------------------

class TestSaveIndex:
    def test_saves_entries_to_file(self, tmp_path, monkeypatch):
        idx = tmp_path / "index.json"
        # index.json parent must exist — tmp_path is the parent here
        monkeypatch.setattr(library_mod, "CONTENT_INDEX", idx)
        entries = [{"url": "https://example.com", "type": "article", "synced": True}]
        _save_index(entries)
        result = json.loads(idx.read_text())
        assert result == entries

    def test_sets_restricted_permissions(self, tmp_path, monkeypatch):
        idx = tmp_path / "index.json"
        monkeypatch.setattr(library_mod, "CONTENT_INDEX", idx)
        _save_index([])
        file_mode = stat.S_IMODE(idx.stat().st_mode)
        assert file_mode == 0o600

    def test_round_trip_load_after_save(self, tmp_path, monkeypatch):
        idx = tmp_path / "index.json"
        monkeypatch.setattr(library_mod, "CONTENT_INDEX", idx)
        entries = [
            {"url": "https://a.com", "type": "article", "synced": True},
            {"url": "https://youtu.be/abc", "type": "youtube", "synced": False},
        ]
        _save_index(entries)
        loaded = _load_index()
        assert loaded == entries

    def test_save_does_not_mutate_input(self, tmp_path, monkeypatch):
        idx = tmp_path / "index.json"
        monkeypatch.setattr(library_mod, "CONTENT_INDEX", idx)
        entries = [{"url": "https://example.com", "synced": False}]
        original_id = id(entries)
        _save_index(entries)
        assert id(entries) == original_id
        assert entries[0]["synced"] is False  # not mutated

    def test_saves_empty_list(self, tmp_path, monkeypatch):
        idx = tmp_path / "index.json"
        monkeypatch.setattr(library_mod, "CONTENT_INDEX", idx)
        _save_index([])
        assert json.loads(idx.read_text()) == []

    def test_overwrites_existing_index(self, tmp_path, monkeypatch):
        idx = tmp_path / "index.json"
        monkeypatch.setattr(library_mod, "CONTENT_INDEX", idx)
        _save_index([{"url": "https://first.com", "synced": True}])
        _save_index([{"url": "https://second.com", "synced": True}])
        result = json.loads(idx.read_text())
        assert len(result) == 1
        assert result[0]["url"] == "https://second.com"
