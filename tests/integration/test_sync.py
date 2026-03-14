"""Integration tests for the sync command — re-uploads unsynced entries."""

import json
import pytest
from click.testing import CliRunner

from brain.cli import main
from brain.journal import _build_frontmatter, _parse_frontmatter


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _write_journal_entry(journal_dir, filename, body, synced, tags=None):
    """Write a journal .md file with correct frontmatter."""
    fm = _build_frontmatter(tags or [], synced=synced)
    path = journal_dir / filename
    path.write_text(fm + body)
    return path


def _write_lesson_entry(lessons_dir, filename, text, synced, category="general"):
    """Write a lesson .json file."""
    data = {
        "date": "2026-01-01T00:00:00",
        "text": text,
        "category": category,
        "tags": [],
        "synced": synced,
    }
    path = lessons_dir / filename
    path.write_text(json.dumps(data, indent=2))
    return path


def _write_content_index(content_index, entries):
    content_index.write_text(json.dumps(entries, indent=2))


# ---------------------------------------------------------------------------
# sync — journal entries
# ---------------------------------------------------------------------------

class TestSyncJournalEntries:
    def test_unsynced_journal_entry_gets_uploaded(self, patch_paths, patch_client, monkeypatch):
        # Patch the cli module's get_client reference
        from contextlib import asynccontextmanager
        client = patch_client

        @asynccontextmanager
        async def _fake():
            yield client

        monkeypatch.setattr("brain.cli.get_client", _fake, raising=False)

        _write_journal_entry(
            patch_paths["journal_dir"], "2026-01-01_000000.md",
            "My unsynced thought.", synced=False
        )

        runner = CliRunner()
        result = runner.invoke(main, ["sync"])
        assert result.exit_code == 0
        client.sources.add_text.assert_called_once()

    def test_unsynced_journal_entry_marked_synced_after_upload(self, patch_paths, patch_client, monkeypatch):
        from contextlib import asynccontextmanager
        client = patch_client

        @asynccontextmanager
        async def _fake():
            yield client

        monkeypatch.setattr("brain.cli.get_client", _fake, raising=False)

        path = _write_journal_entry(
            patch_paths["journal_dir"], "2026-01-01_000000.md",
            "Sync me.", synced=False
        )

        runner = CliRunner()
        runner.invoke(main, ["sync"])

        content = path.read_text()
        meta, body = _parse_frontmatter(content)
        assert meta["synced"] is True

    def test_already_synced_journal_entry_not_re_uploaded(self, patch_paths, patch_client, monkeypatch):
        from contextlib import asynccontextmanager
        client = patch_client

        @asynccontextmanager
        async def _fake():
            yield client

        monkeypatch.setattr("brain.cli.get_client", _fake, raising=False)

        _write_journal_entry(
            patch_paths["journal_dir"], "2026-01-01_000000.md",
            "Already synced.", synced=True
        )

        runner = CliRunner()
        runner.invoke(main, ["sync"])
        client.sources.add_text.assert_not_called()


# ---------------------------------------------------------------------------
# sync — lesson entries
# ---------------------------------------------------------------------------

class TestSyncLessonEntries:
    def test_unsynced_lesson_gets_uploaded(self, patch_paths, patch_client, monkeypatch):
        from contextlib import asynccontextmanager
        client = patch_client

        @asynccontextmanager
        async def _fake():
            yield client

        monkeypatch.setattr("brain.cli.get_client", _fake, raising=False)

        _write_lesson_entry(
            patch_paths["lessons_dir"], "2026-01-01_000000.json",
            "Learn to test.", synced=False
        )

        runner = CliRunner()
        result = runner.invoke(main, ["sync"])
        assert result.exit_code == 0
        client.sources.add_text.assert_called_once()

    def test_unsynced_lesson_marked_synced_after_upload(self, patch_paths, patch_client, monkeypatch):
        from contextlib import asynccontextmanager
        client = patch_client

        @asynccontextmanager
        async def _fake():
            yield client

        monkeypatch.setattr("brain.cli.get_client", _fake, raising=False)

        path = _write_lesson_entry(
            patch_paths["lessons_dir"], "2026-01-01_000000.json",
            "Sync this lesson.", synced=False
        )

        runner = CliRunner()
        runner.invoke(main, ["sync"])

        data = json.loads(path.read_text())
        assert data["synced"] is True

    def test_already_synced_lesson_not_re_uploaded(self, patch_paths, patch_client, monkeypatch):
        from contextlib import asynccontextmanager
        client = patch_client

        @asynccontextmanager
        async def _fake():
            yield client

        monkeypatch.setattr("brain.cli.get_client", _fake, raising=False)

        _write_lesson_entry(
            patch_paths["lessons_dir"], "2026-01-01_000000.json",
            "Already done.", synced=True
        )

        runner = CliRunner()
        runner.invoke(main, ["sync"])
        client.sources.add_text.assert_not_called()


# ---------------------------------------------------------------------------
# sync — content entries
# ---------------------------------------------------------------------------

class TestSyncContentEntries:
    def test_unsynced_url_gets_uploaded(self, patch_paths, patch_client, monkeypatch):
        from contextlib import asynccontextmanager
        client = patch_client

        @asynccontextmanager
        async def _fake():
            yield client

        monkeypatch.setattr("brain.cli.get_client", _fake, raising=False)

        _write_content_index(patch_paths["content_index"], [
            {"url": "https://example.com/article", "type": "article", "synced": False, "tags": [], "added": "2026-01-01"}
        ])

        runner = CliRunner()
        result = runner.invoke(main, ["sync"])
        assert result.exit_code == 0
        client.sources.add_url.assert_called_once()

    def test_unsynced_url_marked_synced_after_upload(self, patch_paths, patch_client, monkeypatch):
        from contextlib import asynccontextmanager
        client = patch_client

        @asynccontextmanager
        async def _fake():
            yield client

        monkeypatch.setattr("brain.cli.get_client", _fake, raising=False)

        import brain.library as library_mod
        monkeypatch.setattr(library_mod, "CONTENT_INDEX", patch_paths["content_index"])

        _write_content_index(patch_paths["content_index"], [
            {"url": "https://example.com/article", "type": "article", "synced": False, "tags": [], "added": "2026-01-01"}
        ])

        runner = CliRunner()
        runner.invoke(main, ["sync"])

        entries = json.loads(patch_paths["content_index"].read_text())
        assert entries[0]["synced"] is True

    def test_already_synced_url_not_re_uploaded(self, patch_paths, patch_client, monkeypatch):
        from contextlib import asynccontextmanager
        client = patch_client

        @asynccontextmanager
        async def _fake():
            yield client

        monkeypatch.setattr("brain.cli.get_client", _fake, raising=False)

        _write_content_index(patch_paths["content_index"], [
            {"url": "https://example.com/done", "type": "article", "synced": True, "tags": [], "added": "2026-01-01"}
        ])

        runner = CliRunner()
        runner.invoke(main, ["sync"])
        client.sources.add_url.assert_not_called()


# ---------------------------------------------------------------------------
# sync — without setup
# ---------------------------------------------------------------------------

class TestSyncWithoutSetup:
    def test_sync_without_config_shows_error(self, tmp_path, monkeypatch):
        import brain.config as config_mod
        monkeypatch.setattr(config_mod, "CONFIG_PATH", tmp_path / "nonexistent.json")

        runner = CliRunner()
        result = runner.invoke(main, ["sync"])
        assert result.exit_code == 0  # CLI handles error gracefully
        assert "brain setup" in result.output or "Not set up" in result.output
