"""Integration tests for library.generate() and list_content()."""

import json
import pytest
from unittest.mock import MagicMock


# ---------------------------------------------------------------------------
# generate() — podcast
# ---------------------------------------------------------------------------

class TestGeneratePodcast:
    @pytest.mark.asyncio
    async def test_podcast_calls_generate_audio(self, patch_paths, patch_client):
        from brain.library import generate
        mock_status = MagicMock()
        mock_status.task_id = "audio-task-1"
        patch_client.artifacts.generate_audio.return_value = mock_status

        await generate("podcast")
        patch_client.artifacts.generate_audio.assert_called_once()

    @pytest.mark.asyncio
    async def test_podcast_waits_for_completion(self, patch_paths, patch_client):
        from brain.library import generate
        mock_status = MagicMock()
        mock_status.task_id = "audio-task-1"
        patch_client.artifacts.generate_audio.return_value = mock_status

        await generate("podcast")
        patch_client.artifacts.wait_for_completion.assert_called_once()

    @pytest.mark.asyncio
    async def test_podcast_uses_library_notebook_id(self, patch_paths, patch_client):
        from brain.library import generate
        mock_status = MagicMock()
        mock_status.task_id = "audio-task-1"
        patch_client.artifacts.generate_audio.return_value = mock_status

        await generate("podcast")
        call_args = patch_client.artifacts.generate_audio.call_args
        assert call_args[0][0] == "library-nb-id-ghi789"

    @pytest.mark.asyncio
    async def test_podcast_download_calls_download_audio(self, patch_paths, patch_client):
        from brain.library import generate
        mock_status = MagicMock()
        mock_status.task_id = "audio-task-1"
        patch_client.artifacts.generate_audio.return_value = mock_status

        await generate("podcast", download=True)
        patch_client.artifacts.download_audio.assert_called_once()

    @pytest.mark.asyncio
    async def test_podcast_no_download_skips_download(self, patch_paths, patch_client):
        from brain.library import generate
        mock_status = MagicMock()
        mock_status.task_id = "audio-task-1"
        patch_client.artifacts.generate_audio.return_value = mock_status

        await generate("podcast", download=False)
        patch_client.artifacts.download_audio.assert_not_called()


# ---------------------------------------------------------------------------
# generate() — summary
# ---------------------------------------------------------------------------

class TestGenerateSummary:
    @pytest.mark.asyncio
    async def test_summary_calls_generate_report(self, patch_paths, patch_client):
        from brain.library import generate
        mock_status = MagicMock()
        mock_status.task_id = "report-task-1"
        patch_client.artifacts.generate_report.return_value = mock_status

        await generate("summary")
        patch_client.artifacts.generate_report.assert_called_once()

    @pytest.mark.asyncio
    async def test_summary_waits_for_completion(self, patch_paths, patch_client):
        from brain.library import generate
        mock_status = MagicMock()
        mock_status.task_id = "report-task-1"
        patch_client.artifacts.generate_report.return_value = mock_status

        await generate("summary")
        patch_client.artifacts.wait_for_completion.assert_called_once()

    @pytest.mark.asyncio
    async def test_summary_download_calls_download_report(self, patch_paths, patch_client):
        from brain.library import generate
        mock_status = MagicMock()
        mock_status.task_id = "report-task-1"
        patch_client.artifacts.generate_report.return_value = mock_status

        await generate("summary", download=True)
        patch_client.artifacts.download_report.assert_called_once()


# ---------------------------------------------------------------------------
# generate() — mindmap
# ---------------------------------------------------------------------------

class TestGenerateMindmap:
    @pytest.mark.asyncio
    async def test_mindmap_calls_generate_mind_map(self, patch_paths, patch_client):
        from brain.library import generate
        patch_client.artifacts.generate_mind_map.return_value = {"nodes": []}

        await generate("mindmap")
        patch_client.artifacts.generate_mind_map.assert_called_once()

    @pytest.mark.asyncio
    async def test_mindmap_download_writes_json_file(self, patch_paths, patch_client):
        from brain.library import generate
        patch_client.artifacts.generate_mind_map.return_value = {"nodes": ["a", "b"]}

        await generate("mindmap", download=True)
        # Check that at least one .json file was written in content output dir
        output_dir = patch_paths["cfg_path"].parent / "output" / "content"
        json_files = list(output_dir.glob("*.json"))
        assert len(json_files) == 1

    @pytest.mark.asyncio
    async def test_mindmap_download_file_content_matches(self, patch_paths, patch_client):
        from brain.library import generate
        mind_map_data = {"nodes": ["concept1", "concept2"]}
        patch_client.artifacts.generate_mind_map.return_value = mind_map_data

        await generate("mindmap", download=True)
        output_dir = patch_paths["cfg_path"].parent / "output" / "content"
        json_files = list(output_dir.glob("*.json"))
        loaded = json.loads(json_files[0].read_text())
        assert loaded == mind_map_data


# ---------------------------------------------------------------------------
# generate() — unknown type
# ---------------------------------------------------------------------------

class TestGenerateUnknownType:
    @pytest.mark.asyncio
    async def test_unknown_type_raises_system_exit(self, patch_paths, patch_client):
        from brain.library import generate
        with pytest.raises(SystemExit):
            await generate("unknown_type")


# ---------------------------------------------------------------------------
# list_content()
# ---------------------------------------------------------------------------

class TestListContent:
    @pytest.mark.asyncio
    async def test_list_content_empty_index_does_not_crash(self, patch_paths, patch_client):
        from brain.library import list_content
        # No index file — should print "No content saved yet"
        await list_content()  # must not raise

    @pytest.mark.asyncio
    async def test_list_content_with_entries_does_not_crash(self, patch_paths, patch_client):
        from brain.library import list_content
        import brain.library as library_mod
        entries = [
            {"url": "https://example.com/a", "type": "article", "tags": ["ai"], "added": "2026-01-01", "synced": True},
            {"url": "https://youtu.be/abc", "type": "youtube", "tags": [], "added": "2026-01-02", "synced": False},
        ]
        patch_paths["content_index"].write_text(json.dumps(entries))
        library_mod.CONTENT_INDEX.write_text(json.dumps(entries)) if library_mod.CONTENT_INDEX != patch_paths["content_index"] else None

        await list_content()  # must not raise
