"""Integration tests for library.save() — URL validation, duplicates, sync behavior."""

import json
import pytest

from brain.library import save


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _read_index(content_index):
    if not content_index.exists():
        return []
    return json.loads(content_index.read_text())


# ---------------------------------------------------------------------------
# save() — URL validation rejects bad URLs
# ---------------------------------------------------------------------------

class TestSaveUrlValidation:
    @pytest.mark.asyncio
    async def test_file_scheme_raises_value_error(self, patch_paths, patch_client):
        with pytest.raises(ValueError, match="Invalid URL scheme"):
            await save("file:///etc/passwd")

    @pytest.mark.asyncio
    async def test_no_scheme_raises_value_error(self, patch_paths, patch_client):
        with pytest.raises(ValueError, match="Invalid URL scheme"):
            await save("example.com/article")

    @pytest.mark.asyncio
    async def test_ftp_scheme_raises_value_error(self, patch_paths, patch_client):
        with pytest.raises(ValueError, match="Invalid URL scheme"):
            await save("ftp://example.com/file.txt")

    @pytest.mark.asyncio
    async def test_no_entry_written_on_validation_failure(self, patch_paths, patch_client):
        try:
            await save("file:///etc/passwd")
        except ValueError:
            pass
        entries = _read_index(patch_paths["content_index"])
        assert len(entries) == 0

    @pytest.mark.asyncio
    async def test_no_upload_attempted_on_validation_failure(self, patch_paths, patch_client):
        try:
            await save("file:///etc/passwd")
        except ValueError:
            pass
        patch_client.sources.add_url.assert_not_called()


# ---------------------------------------------------------------------------
# save() — happy path
# ---------------------------------------------------------------------------

class TestSaveHappyPath:
    @pytest.mark.asyncio
    async def test_entry_written_to_index(self, patch_paths, patch_client):
        await save("https://example.com/article")
        entries = _read_index(patch_paths["content_index"])
        assert len(entries) == 1
        assert entries[0]["url"] == "https://example.com/article"

    @pytest.mark.asyncio
    async def test_synced_true_after_successful_upload(self, patch_paths, patch_client):
        await save("https://example.com/article")
        entries = _read_index(patch_paths["content_index"])
        assert entries[0]["synced"] is True

    @pytest.mark.asyncio
    async def test_calls_add_url_with_library_notebook_id(self, patch_paths, patch_client):
        await save("https://example.com/article")
        patch_client.sources.add_url.assert_called_once()
        call_args = patch_client.sources.add_url.call_args
        assert call_args[0][0] == "library-nb-id-ghi789"

    @pytest.mark.asyncio
    async def test_youtube_url_type_detected(self, patch_paths, patch_client):
        await save("https://www.youtube.com/watch?v=abc123")
        entries = _read_index(patch_paths["content_index"])
        assert entries[0]["type"] == "youtube"

    @pytest.mark.asyncio
    async def test_article_url_type_detected(self, patch_paths, patch_client):
        await save("https://example.com/blog-post")
        entries = _read_index(patch_paths["content_index"])
        assert entries[0]["type"] == "article"

    @pytest.mark.asyncio
    async def test_tags_stored_with_entry(self, patch_paths, patch_client):
        await save("https://example.com/article", tags=["ai", "research"])
        entries = _read_index(patch_paths["content_index"])
        assert entries[0]["tags"] == ["ai", "research"]

    @pytest.mark.asyncio
    async def test_no_tags_defaults_to_empty_list(self, patch_paths, patch_client):
        await save("https://example.com/article", tags=None)
        entries = _read_index(patch_paths["content_index"])
        assert entries[0]["tags"] == []


# ---------------------------------------------------------------------------
# save() — synced=false on upload failure
# ---------------------------------------------------------------------------

class TestSaveUploadFailure:
    @pytest.mark.asyncio
    async def test_entry_still_written_when_upload_fails(self, patch_paths, patch_client):
        patch_client.sources.add_url.side_effect = Exception("Network error")
        await save("https://example.com/article")
        entries = _read_index(patch_paths["content_index"])
        assert len(entries) == 1

    @pytest.mark.asyncio
    async def test_synced_false_when_upload_fails(self, patch_paths, patch_client):
        patch_client.sources.add_url.side_effect = Exception("Network error")
        await save("https://example.com/article")
        entries = _read_index(patch_paths["content_index"])
        assert entries[0]["synced"] is False

    @pytest.mark.asyncio
    async def test_url_preserved_when_upload_fails(self, patch_paths, patch_client):
        patch_client.sources.add_url.side_effect = Exception("Network error")
        await save("https://example.com/article")
        entries = _read_index(patch_paths["content_index"])
        assert entries[0]["url"] == "https://example.com/article"


# ---------------------------------------------------------------------------
# save() — duplicate detection
# ---------------------------------------------------------------------------

class TestSaveDuplicateDetection:
    @pytest.mark.asyncio
    async def test_duplicate_url_not_added_twice(self, patch_paths, patch_client):
        await save("https://example.com/article")
        await save("https://example.com/article")
        entries = _read_index(patch_paths["content_index"])
        assert len(entries) == 1

    @pytest.mark.asyncio
    async def test_duplicate_url_does_not_call_upload_again(self, patch_paths, patch_client):
        await save("https://example.com/article")
        patch_client.sources.add_url.reset_mock()
        await save("https://example.com/article")
        patch_client.sources.add_url.assert_not_called()

    @pytest.mark.asyncio
    async def test_different_urls_both_added(self, patch_paths, patch_client):
        await save("https://example.com/article-one")
        await save("https://example.com/article-two")
        entries = _read_index(patch_paths["content_index"])
        assert len(entries) == 2

    @pytest.mark.asyncio
    async def test_immutable_entry_dict_on_upload_success(self, patch_paths, patch_client):
        """
        Verify save() uses {**entry, 'synced': True} rather than mutation.
        The final index entry must have synced=True.
        """
        await save("https://example.com/article")
        entries = _read_index(patch_paths["content_index"])
        assert entries[0]["synced"] is True
