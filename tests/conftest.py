"""Shared fixtures for the second-brain test suite."""

import json
import pytest
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock


# ---------------------------------------------------------------------------
# Config / directory fixtures
# ---------------------------------------------------------------------------

@pytest.fixture
def config_data():
    """Valid config dict."""
    return {
        "journal_notebook_id": "journal-nb-id-abc123",
        "lessons_notebook_id": "lessons-nb-id-def456",
        "library_notebook_id": "library-nb-id-ghi789",
    }


@pytest.fixture
def config_file(tmp_path, config_data):
    """Write a valid config.json to tmp_path and return its path."""
    cfg_path = tmp_path / "config.json"
    cfg_path.write_text(json.dumps(config_data))
    return cfg_path


# ---------------------------------------------------------------------------
# Mock NotebookLM client
# ---------------------------------------------------------------------------

@pytest.fixture
def mock_client():
    """A fully-mocked NotebookLM async client."""
    client = MagicMock()
    client.sources = MagicMock()
    client.sources.add_text = AsyncMock()
    client.sources.add_url = AsyncMock()
    client.notebooks = MagicMock()
    client.notebooks.create = AsyncMock()
    client.artifacts = MagicMock()
    client.artifacts.generate_audio = AsyncMock()
    client.artifacts.generate_mind_map = AsyncMock()
    client.artifacts.generate_report = AsyncMock()
    client.artifacts.generate_quiz = AsyncMock()
    client.artifacts.wait_for_completion = AsyncMock()
    client.artifacts.download_audio = AsyncMock()
    client.artifacts.download_report = AsyncMock()
    client.artifacts.download_quiz = AsyncMock()
    client.chat = MagicMock()
    client.chat.ask = AsyncMock()
    # Support async context manager protocol
    client.__aenter__ = AsyncMock(return_value=client)
    client.__aexit__ = AsyncMock(return_value=False)
    return client


@pytest.fixture
def patch_client(mock_client, monkeypatch):
    """Patch get_client() in all modules to return mock_client."""
    from contextlib import asynccontextmanager

    @asynccontextmanager
    async def _fake_get_client():
        yield mock_client

    monkeypatch.setattr("brain.client.get_client", _fake_get_client)
    monkeypatch.setattr("brain.journal.get_client", _fake_get_client)
    monkeypatch.setattr("brain.lessons.get_client", _fake_get_client)
    monkeypatch.setattr("brain.library.get_client", _fake_get_client)
    monkeypatch.setattr("brain.setup.get_client", _fake_get_client)
    return mock_client


# ---------------------------------------------------------------------------
# Patch config paths to use tmp_path
# ---------------------------------------------------------------------------

@pytest.fixture
def patch_paths(tmp_path, config_data, monkeypatch):
    """
    Redirect all module-level path constants to tmp_path.
    Also writes a valid config.json so load_config() succeeds.
    """
    cfg_path = tmp_path / "config.json"
    cfg_path.write_text(json.dumps(config_data))

    data_dir = tmp_path / "data"
    journal_dir = data_dir / "journal"
    lessons_dir = data_dir / "lessons"
    content_dir = data_dir / "content"
    output_dir = tmp_path / "output"
    weekly_dir = output_dir / "weekly"
    monthly_dir = output_dir / "monthly"
    content_output_dir = output_dir / "content"

    for d in [journal_dir, lessons_dir, content_dir, weekly_dir, monthly_dir, content_output_dir]:
        d.mkdir(parents=True, exist_ok=True)

    content_index = content_dir / "index.json"

    import brain.config as config_mod
    import brain.journal as journal_mod
    import brain.lessons as lessons_mod
    import brain.library as library_mod

    monkeypatch.setattr(config_mod, "CONFIG_PATH", cfg_path)
    monkeypatch.setattr(config_mod, "JOURNAL_DIR", journal_dir)
    monkeypatch.setattr(config_mod, "LESSONS_DIR", lessons_dir)
    monkeypatch.setattr(config_mod, "CONTENT_DIR", content_dir)
    monkeypatch.setattr(config_mod, "CONTENT_INDEX", content_index)
    monkeypatch.setattr(config_mod, "WEEKLY_DIR", weekly_dir)
    monkeypatch.setattr(config_mod, "MONTHLY_DIR", monthly_dir)
    monkeypatch.setattr(config_mod, "CONTENT_OUTPUT_DIR", content_output_dir)

    monkeypatch.setattr(journal_mod, "JOURNAL_DIR", journal_dir)
    monkeypatch.setattr(journal_mod, "WEEKLY_DIR", weekly_dir)

    monkeypatch.setattr(lessons_mod, "LESSONS_DIR", lessons_dir)
    monkeypatch.setattr(lessons_mod, "MONTHLY_DIR", monthly_dir)

    monkeypatch.setattr(library_mod, "CONTENT_INDEX", content_index)
    monkeypatch.setattr(library_mod, "CONTENT_OUTPUT_DIR", content_output_dir)

    return {
        "cfg_path": cfg_path,
        "journal_dir": journal_dir,
        "lessons_dir": lessons_dir,
        "content_dir": content_dir,
        "content_index": content_index,
    }
