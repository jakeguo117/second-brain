"""Integration tests for journal.dump() — file persistence + upload behavior."""

import json
import pytest
import asyncio

from brain.journal import dump, _parse_frontmatter
from brain.config import validate_text


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _read_journal_files(journal_dir):
    """Return a list of (path, metadata, body) for all .md files."""
    results = []
    for f in sorted(journal_dir.glob("*.md")):
        content = f.read_text()
        meta, body = _parse_frontmatter(content)
        results.append((f, meta, body))
    return results


# ---------------------------------------------------------------------------
# dump() — happy path
# ---------------------------------------------------------------------------

class TestDumpHappyPath:
    @pytest.mark.asyncio
    async def test_creates_file_in_journal_dir(self, patch_paths, patch_client):
        await dump("Today I learned something great.")
        files = list(patch_paths["journal_dir"].glob("*.md"))
        assert len(files) == 1

    @pytest.mark.asyncio
    async def test_file_content_contains_text(self, patch_paths, patch_client):
        await dump("My important thought.")
        entries = _read_journal_files(patch_paths["journal_dir"])
        assert len(entries) == 1
        _, meta, body = entries[0]
        assert "My important thought." in body

    @pytest.mark.asyncio
    async def test_synced_true_after_successful_upload(self, patch_paths, patch_client):
        await dump("Upload succeeds.")
        entries = _read_journal_files(patch_paths["journal_dir"])
        _, meta, _ = entries[0]
        assert meta["synced"] is True

    @pytest.mark.asyncio
    async def test_calls_add_text_with_correct_notebook_id(self, patch_paths, patch_client):
        await dump("Check notebook ID.")
        patch_client.sources.add_text.assert_called_once()
        call_args = patch_client.sources.add_text.call_args
        # First positional arg is notebook_id
        assert call_args[0][0] == "journal-nb-id-abc123"

    @pytest.mark.asyncio
    async def test_tags_stored_in_frontmatter(self, patch_paths, patch_client):
        await dump("Tagged entry.", tags=["python", "testing"])
        entries = _read_journal_files(patch_paths["journal_dir"])
        _, meta, _ = entries[0]
        assert meta["tags"] == ["python", "testing"]

    @pytest.mark.asyncio
    async def test_no_tags_stored_as_empty_list(self, patch_paths, patch_client):
        await dump("No tags.", tags=None)
        entries = _read_journal_files(patch_paths["journal_dir"])
        _, meta, _ = entries[0]
        assert meta["tags"] == []


# ---------------------------------------------------------------------------
# dump() — write-before-upload guarantee
# ---------------------------------------------------------------------------

class TestDumpWriteBeforeUpload:
    @pytest.mark.asyncio
    async def test_file_exists_even_when_upload_fails(self, patch_paths, patch_client):
        patch_client.sources.add_text.side_effect = Exception("Network error")
        await dump("Offline entry.")
        files = list(patch_paths["journal_dir"].glob("*.md"))
        assert len(files) == 1

    @pytest.mark.asyncio
    async def test_synced_false_when_upload_fails(self, patch_paths, patch_client):
        patch_client.sources.add_text.side_effect = Exception("Network error")
        await dump("Offline entry.")
        entries = _read_journal_files(patch_paths["journal_dir"])
        _, meta, _ = entries[0]
        assert meta["synced"] is False

    @pytest.mark.asyncio
    async def test_body_preserved_when_upload_fails(self, patch_paths, patch_client):
        patch_client.sources.add_text.side_effect = Exception("Network error")
        await dump("Important offline thought.")
        entries = _read_journal_files(patch_paths["journal_dir"])
        _, _, body = entries[0]
        assert "Important offline thought." in body


# ---------------------------------------------------------------------------
# dump() — validation
# ---------------------------------------------------------------------------

class TestDumpValidation:
    @pytest.mark.asyncio
    async def test_empty_text_raises_value_error(self, patch_paths, patch_client):
        with pytest.raises(ValueError, match="cannot be empty"):
            await dump("")

    @pytest.mark.asyncio
    async def test_whitespace_only_raises_value_error(self, patch_paths, patch_client):
        with pytest.raises(ValueError, match="cannot be empty"):
            await dump("   ")

    @pytest.mark.asyncio
    async def test_no_file_created_on_validation_error(self, patch_paths, patch_client):
        try:
            await dump("")
        except ValueError:
            pass
        files = list(patch_paths["journal_dir"].glob("*.md"))
        assert len(files) == 0
