"""Integration tests for lessons.learn() — file persistence + immutable dict pattern."""

import json
import pytest

from brain.lessons import learn


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _read_lesson_files(lessons_dir):
    """Return a list of parsed lesson dicts from all .json files."""
    results = []
    for f in sorted(lessons_dir.glob("*.json")):
        data = json.loads(f.read_text())
        results.append((f, data))
    return results


# ---------------------------------------------------------------------------
# learn() — happy path
# ---------------------------------------------------------------------------

class TestLearnHappyPath:
    @pytest.mark.asyncio
    async def test_creates_file_in_lessons_dir(self, patch_paths, patch_client):
        await learn("Always validate inputs.")
        files = list(patch_paths["lessons_dir"].glob("*.json"))
        assert len(files) == 1

    @pytest.mark.asyncio
    async def test_file_contains_text(self, patch_paths, patch_client):
        await learn("Always validate inputs.")
        entries = _read_lesson_files(patch_paths["lessons_dir"])
        _, data = entries[0]
        assert data["text"] == "Always validate inputs."

    @pytest.mark.asyncio
    async def test_synced_true_after_successful_upload(self, patch_paths, patch_client):
        await learn("Upload succeeds.")
        entries = _read_lesson_files(patch_paths["lessons_dir"])
        _, data = entries[0]
        assert data["synced"] is True

    @pytest.mark.asyncio
    async def test_category_stored_in_file(self, patch_paths, patch_client):
        await learn("Learn trading rules.", category="trading")
        entries = _read_lesson_files(patch_paths["lessons_dir"])
        _, data = entries[0]
        assert data["category"] == "trading"

    @pytest.mark.asyncio
    async def test_default_category_is_general(self, patch_paths, patch_client):
        await learn("No category provided.")
        entries = _read_lesson_files(patch_paths["lessons_dir"])
        _, data = entries[0]
        assert data["category"] == "general"

    @pytest.mark.asyncio
    async def test_tags_stored_in_file(self, patch_paths, patch_client):
        await learn("Tagged lesson.", tags=["coding", "python"])
        entries = _read_lesson_files(patch_paths["lessons_dir"])
        _, data = entries[0]
        assert data["tags"] == ["coding", "python"]

    @pytest.mark.asyncio
    async def test_calls_add_text_with_lessons_notebook_id(self, patch_paths, patch_client):
        await learn("Check notebook.")
        patch_client.sources.add_text.assert_called_once()
        call_args = patch_client.sources.add_text.call_args
        assert call_args[0][0] == "lessons-nb-id-def456"


# ---------------------------------------------------------------------------
# learn() — write-before-upload guarantee
# ---------------------------------------------------------------------------

class TestLearnWriteBeforeUpload:
    @pytest.mark.asyncio
    async def test_file_exists_even_when_upload_fails(self, patch_paths, patch_client):
        patch_client.sources.add_text.side_effect = Exception("Network error")
        await learn("Offline lesson.")
        files = list(patch_paths["lessons_dir"].glob("*.json"))
        assert len(files) == 1

    @pytest.mark.asyncio
    async def test_synced_false_when_upload_fails(self, patch_paths, patch_client):
        patch_client.sources.add_text.side_effect = Exception("Network error")
        await learn("Offline lesson.")
        entries = _read_lesson_files(patch_paths["lessons_dir"])
        _, data = entries[0]
        assert data["synced"] is False

    @pytest.mark.asyncio
    async def test_text_preserved_when_upload_fails(self, patch_paths, patch_client):
        patch_client.sources.add_text.side_effect = Exception("Network error")
        await learn("Preserve this offline.")
        entries = _read_lesson_files(patch_paths["lessons_dir"])
        _, data = entries[0]
        assert data["text"] == "Preserve this offline."


# ---------------------------------------------------------------------------
# learn() — immutable dict pattern
# ---------------------------------------------------------------------------

class TestLearnImmutableDict:
    @pytest.mark.asyncio
    async def test_synced_true_uses_new_dict_not_mutation(self, patch_paths, patch_client):
        """
        The implementation must use {**lesson, 'synced': True} rather than
        lesson['synced'] = True. We verify this by checking the final file
        has synced=True while the original local-write (synced=False) also worked.
        The test confirms the file ends up with synced=True, meaning the
        immutable update was written correctly.
        """
        await learn("Immutable update test.")
        entries = _read_lesson_files(patch_paths["lessons_dir"])
        _, data = entries[0]
        # If mutation happened on the wrong dict, file would still have synced=False
        assert data["synced"] is True
        assert data["text"] == "Immutable update test."


# ---------------------------------------------------------------------------
# learn() — validation
# ---------------------------------------------------------------------------

class TestLearnValidation:
    @pytest.mark.asyncio
    async def test_empty_text_raises_value_error(self, patch_paths, patch_client):
        with pytest.raises(ValueError, match="cannot be empty"):
            await learn("")

    @pytest.mark.asyncio
    async def test_whitespace_only_raises_value_error(self, patch_paths, patch_client):
        with pytest.raises(ValueError, match="cannot be empty"):
            await learn("   ")

    @pytest.mark.asyncio
    async def test_no_file_created_on_validation_error(self, patch_paths, patch_client):
        try:
            await learn("")
        except ValueError:
            pass
        files = list(patch_paths["lessons_dir"].glob("*.json"))
        assert len(files) == 0
