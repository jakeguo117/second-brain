"""CLI tests using Click's test runner."""

import json
import pytest
from click.testing import CliRunner
from unittest.mock import AsyncMock, patch, MagicMock
from contextlib import asynccontextmanager

from brain.cli import main


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture
def runner():
    return CliRunner()


@pytest.fixture
def mock_async_run(monkeypatch):
    """Patch run_async to be a no-op (avoids real async execution in CLI tests)."""
    calls = []

    def _fake_run_async(coro):
        # Close the coroutine to avoid 'was never awaited' warnings
        try:
            coro.close()
        except Exception:
            pass
        calls.append(coro)

    monkeypatch.setattr("brain.cli.run_async", _fake_run_async)
    return calls


@pytest.fixture
def patched_dirs(tmp_path, monkeypatch):
    """Redirect ensure_dirs to a no-op so CLI tests don't write to real dirs."""
    monkeypatch.setattr("brain.cli.ensure_dirs", lambda: None)


# ---------------------------------------------------------------------------
# --help
# ---------------------------------------------------------------------------

class TestHelpOutput:
    def test_main_help_exits_zero(self, runner):
        result = runner.invoke(main, ["--help"])
        assert result.exit_code == 0

    def test_main_help_shows_description(self, runner):
        result = runner.invoke(main, ["--help"])
        assert "Second Brain" in result.output

    def test_dump_help_exits_zero(self, runner):
        result = runner.invoke(main, ["dump", "--help"])
        assert result.exit_code == 0

    def test_learn_help_exits_zero(self, runner):
        result = runner.invoke(main, ["learn", "--help"])
        assert result.exit_code == 0

    def test_save_help_exits_zero(self, runner):
        result = runner.invoke(main, ["save", "--help"])
        assert result.exit_code == 0

    def test_weekly_help_exits_zero(self, runner):
        result = runner.invoke(main, ["weekly", "--help"])
        assert result.exit_code == 0

    def test_quiz_help_exits_zero(self, runner):
        result = runner.invoke(main, ["quiz", "--help"])
        assert result.exit_code == 0

    def test_content_help_exits_zero(self, runner):
        result = runner.invoke(main, ["content", "--help"])
        assert result.exit_code == 0

    def test_status_help_exits_zero(self, runner):
        result = runner.invoke(main, ["status", "--help"])
        assert result.exit_code == 0

    def test_sync_help_exits_zero(self, runner):
        result = runner.invoke(main, ["sync", "--help"])
        assert result.exit_code == 0


# ---------------------------------------------------------------------------
# dump — no text shows usage
# ---------------------------------------------------------------------------

class TestDumpCommand:
    def test_dump_no_text_shows_usage(self, runner, patched_dirs):
        result = runner.invoke(main, ["dump"])
        assert result.exit_code == 0
        assert "Usage" in result.output

    def test_dump_with_text_calls_run_async(self, runner, patched_dirs, mock_async_run):
        result = runner.invoke(main, ["dump", "Hello world"])
        assert result.exit_code == 0
        assert len(mock_async_run) == 1

    def test_dump_with_tags_parses_correctly(self, runner, patched_dirs, mock_async_run):
        result = runner.invoke(main, ["dump", "Tagged thought", "--tags", "python,coding"])
        assert result.exit_code == 0

    def test_dump_empty_string_shows_usage(self, runner, patched_dirs):
        result = runner.invoke(main, ["dump", ""])
        # Empty string is falsy in Python — treated as no text
        assert "Usage" in result.output


# ---------------------------------------------------------------------------
# learn — no text shows usage
# ---------------------------------------------------------------------------

class TestLearnCommand:
    def test_learn_no_text_shows_usage(self, runner, patched_dirs):
        result = runner.invoke(main, ["learn"])
        assert result.exit_code == 0
        assert "Usage" in result.output

    def test_learn_with_text_calls_run_async(self, runner, patched_dirs, mock_async_run):
        result = runner.invoke(main, ["learn", "A lesson learned"])
        assert result.exit_code == 0
        assert len(mock_async_run) == 1

    def test_learn_with_category_option(self, runner, patched_dirs, mock_async_run):
        result = runner.invoke(main, ["learn", "Lesson text", "--category", "trading"])
        assert result.exit_code == 0

    def test_learn_with_tags_option(self, runner, patched_dirs, mock_async_run):
        result = runner.invoke(main, ["learn", "Lesson text", "--tags", "a,b,c"])
        assert result.exit_code == 0


# ---------------------------------------------------------------------------
# status — without setup shows error
# ---------------------------------------------------------------------------

class TestStatusCommand:
    def test_status_without_config_shows_error(self, runner, tmp_path, monkeypatch):
        import brain.config as config_mod
        monkeypatch.setattr(config_mod, "CONFIG_PATH", tmp_path / "nonexistent.json")
        monkeypatch.setattr("brain.cli.ensure_dirs", lambda: None)

        result = runner.invoke(main, ["status"])
        assert result.exit_code == 0
        # Should show error message, not crash
        assert "brain setup" in result.output or "Not set up" in result.output

    def test_status_with_valid_config_exits_zero(self, runner, tmp_path, monkeypatch):
        import brain.config as config_mod
        cfg = tmp_path / "config.json"
        cfg.write_text(json.dumps({
            "journal_notebook_id": "j-id-123456789012",
            "lessons_notebook_id": "l-id-123456789012",
            "library_notebook_id": "b-id-123456789012",
        }))
        monkeypatch.setattr(config_mod, "CONFIG_PATH", cfg)
        monkeypatch.setattr(config_mod, "JOURNAL_DIR", tmp_path / "journal")
        monkeypatch.setattr(config_mod, "LESSONS_DIR", tmp_path / "lessons")
        monkeypatch.setattr(config_mod, "CONTENT_INDEX", tmp_path / "index.json")
        monkeypatch.setattr("brain.cli.ensure_dirs", lambda: None)

        result = runner.invoke(main, ["status"])
        assert result.exit_code == 0


# ---------------------------------------------------------------------------
# save — invalid URL shows error without crashing
# ---------------------------------------------------------------------------

class TestSaveCommand:
    def test_save_invalid_url_shows_error(self, runner, tmp_path, monkeypatch):
        import brain.config as config_mod
        cfg = tmp_path / "config.json"
        cfg.write_text(json.dumps({
            "journal_notebook_id": "j",
            "lessons_notebook_id": "l",
            "library_notebook_id": "b",
        }))
        monkeypatch.setattr(config_mod, "CONFIG_PATH", cfg)
        monkeypatch.setattr("brain.cli.ensure_dirs", lambda: None)

        # Patch run_async to actually run the coroutine (so validation fires)
        import asyncio
        monkeypatch.setattr("brain.cli.run_async", asyncio.run)

        result = runner.invoke(main, ["save", "file:///etc/passwd"])
        # Should not crash with a traceback — Click catches SystemExit
        assert "Invalid URL scheme" in result.output or result.exit_code != 0 or isinstance(result.exception, SystemExit)

    def test_save_valid_url_calls_run_async(self, runner, patched_dirs, mock_async_run):
        result = runner.invoke(main, ["save", "https://example.com/article"])
        assert result.exit_code == 0
        assert len(mock_async_run) == 1


# ---------------------------------------------------------------------------
# content subcommands
# ---------------------------------------------------------------------------

class TestContentSubcommands:
    def test_content_podcast_help_exits_zero(self, runner):
        result = runner.invoke(main, ["content", "podcast", "--help"])
        assert result.exit_code == 0

    def test_content_summary_help_exits_zero(self, runner):
        result = runner.invoke(main, ["content", "summary", "--help"])
        assert result.exit_code == 0

    def test_content_mindmap_help_exits_zero(self, runner):
        result = runner.invoke(main, ["content", "mindmap", "--help"])
        assert result.exit_code == 0

    def test_content_list_help_exits_zero(self, runner):
        result = runner.invoke(main, ["content", "list", "--help"])
        assert result.exit_code == 0
