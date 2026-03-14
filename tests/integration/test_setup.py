"""Integration tests for setup.run_setup()."""

import json
import pytest
from unittest.mock import MagicMock, AsyncMock

import brain.config as config_mod
import brain.setup as setup_mod
from brain.config import BrainConfig


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _make_notebook(nb_id):
    nb = MagicMock()
    nb.id = nb_id
    return nb


def _patch_all_paths(monkeypatch, tmp_path):
    """Patch CONFIG_PATH in BOTH config_mod and setup_mod (setup imports it locally)."""
    cfg_path = tmp_path / "config.json"
    monkeypatch.setattr(config_mod, "CONFIG_PATH", cfg_path)
    monkeypatch.setattr(setup_mod, "CONFIG_PATH", cfg_path)
    monkeypatch.setattr(config_mod, "JOURNAL_DIR", tmp_path / "journal")
    monkeypatch.setattr(config_mod, "LESSONS_DIR", tmp_path / "lessons")
    monkeypatch.setattr(config_mod, "CONTENT_DIR", tmp_path / "content")
    monkeypatch.setattr(config_mod, "WEEKLY_DIR", tmp_path / "weekly")
    monkeypatch.setattr(config_mod, "MONTHLY_DIR", tmp_path / "monthly")
    monkeypatch.setattr(config_mod, "CONTENT_OUTPUT_DIR", tmp_path / "content_output")
    return cfg_path


# ---------------------------------------------------------------------------
# run_setup() — happy path
# ---------------------------------------------------------------------------

class TestSetupHappyPath:
    @pytest.mark.asyncio
    async def test_creates_three_notebooks(self, tmp_path, monkeypatch, patch_client):
        _patch_all_paths(monkeypatch, tmp_path)
        patch_client.notebooks.create.side_effect = [
            _make_notebook("journal-id"),
            _make_notebook("lessons-id"),
            _make_notebook("library-id"),
        ]

        from brain.setup import run_setup
        await run_setup()
        assert patch_client.notebooks.create.call_count == 3

    @pytest.mark.asyncio
    async def test_saves_config_after_creation(self, tmp_path, monkeypatch, patch_client):
        cfg_path = _patch_all_paths(monkeypatch, tmp_path)
        patch_client.notebooks.create.side_effect = [
            _make_notebook("j-id"),
            _make_notebook("l-id"),
            _make_notebook("b-id"),
        ]

        from brain.setup import run_setup
        await run_setup()
        assert cfg_path.exists()
        data = json.loads(cfg_path.read_text())
        assert data["journal_notebook_id"] == "j-id"
        assert data["lessons_notebook_id"] == "l-id"
        assert data["library_notebook_id"] == "b-id"

    @pytest.mark.asyncio
    async def test_returns_brain_config(self, tmp_path, monkeypatch, patch_client):
        _patch_all_paths(monkeypatch, tmp_path)
        patch_client.notebooks.create.side_effect = [
            _make_notebook("j-id"),
            _make_notebook("l-id"),
            _make_notebook("b-id"),
        ]

        from brain.setup import run_setup
        result = await run_setup()
        assert isinstance(result, BrainConfig)
        assert result.journal_notebook_id == "j-id"


# ---------------------------------------------------------------------------
# run_setup() — already configured
# ---------------------------------------------------------------------------

class TestSetupAlreadyConfigured:
    @pytest.mark.asyncio
    async def test_setup_raises_system_exit_if_config_exists(self, tmp_path, monkeypatch, patch_client):
        cfg_path = tmp_path / "config.json"
        cfg_path.write_text(json.dumps({
            "journal_notebook_id": "j",
            "lessons_notebook_id": "l",
            "library_notebook_id": "b",
        }))
        monkeypatch.setattr(config_mod, "CONFIG_PATH", cfg_path)
        monkeypatch.setattr(setup_mod, "CONFIG_PATH", cfg_path)

        from brain.setup import run_setup
        with pytest.raises(SystemExit):
            await run_setup()

    @pytest.mark.asyncio
    async def test_setup_does_not_call_create_if_already_configured(self, tmp_path, monkeypatch, patch_client):
        cfg_path = tmp_path / "config.json"
        cfg_path.write_text(json.dumps({
            "journal_notebook_id": "j",
            "lessons_notebook_id": "l",
            "library_notebook_id": "b",
        }))
        monkeypatch.setattr(config_mod, "CONFIG_PATH", cfg_path)
        monkeypatch.setattr(setup_mod, "CONFIG_PATH", cfg_path)

        from brain.setup import run_setup
        try:
            await run_setup()
        except SystemExit:
            pass
        patch_client.notebooks.create.assert_not_called()


# ---------------------------------------------------------------------------
# run_setup() — partial failure
# ---------------------------------------------------------------------------

class TestSetupPartialFailure:
    @pytest.mark.asyncio
    async def test_partial_failure_saves_partial_config(self, tmp_path, monkeypatch, patch_client):
        cfg_path = _patch_all_paths(monkeypatch, tmp_path)

        # First notebook succeeds, second fails
        patch_client.notebooks.create.side_effect = [
            _make_notebook("journal-id"),
            Exception("API error on second notebook"),
        ]

        from brain.setup import run_setup
        with pytest.raises(SystemExit):
            await run_setup()

        # Partial config must have been saved
        assert cfg_path.exists()
        data = json.loads(cfg_path.read_text())
        assert data["journal_notebook_id"] == "journal-id"

    @pytest.mark.asyncio
    async def test_total_failure_does_not_write_config(self, tmp_path, monkeypatch, patch_client):
        cfg_path = _patch_all_paths(monkeypatch, tmp_path)

        # Immediate failure — no notebooks created
        patch_client.notebooks.create.side_effect = Exception("Total failure")

        from brain.setup import run_setup
        with pytest.raises(SystemExit):
            await run_setup()

        # No config should be written when zero notebooks were created
        assert not cfg_path.exists()
