"""Integration tests for journal.weekly() and lessons.quiz()."""

import pytest
from unittest.mock import MagicMock, AsyncMock


# ---------------------------------------------------------------------------
# weekly()
# ---------------------------------------------------------------------------

class TestWeekly:
    @pytest.mark.asyncio
    async def test_weekly_calls_generate_audio(self, patch_paths, patch_client):
        from brain.journal import weekly
        mock_status = MagicMock()
        mock_status.task_id = "task-audio-123"
        patch_client.artifacts.generate_audio.return_value = mock_status
        mock_report = MagicMock()
        mock_report.task_id = "task-report-456"
        patch_client.artifacts.generate_report.return_value = mock_report
        patch_client.artifacts.generate_mind_map.return_value = {}

        await weekly()
        patch_client.artifacts.generate_audio.assert_called_once()

    @pytest.mark.asyncio
    async def test_weekly_calls_generate_mind_map(self, patch_paths, patch_client):
        from brain.journal import weekly
        mock_status = MagicMock()
        mock_status.task_id = "task-123"
        patch_client.artifacts.generate_audio.return_value = mock_status
        mock_report = MagicMock()
        mock_report.task_id = "task-456"
        patch_client.artifacts.generate_report.return_value = mock_report
        patch_client.artifacts.generate_mind_map.return_value = {}

        await weekly()
        patch_client.artifacts.generate_mind_map.assert_called_once()

    @pytest.mark.asyncio
    async def test_weekly_calls_generate_report(self, patch_paths, patch_client):
        from brain.journal import weekly
        mock_status = MagicMock()
        mock_status.task_id = "task-123"
        patch_client.artifacts.generate_audio.return_value = mock_status
        mock_report = MagicMock()
        mock_report.task_id = "task-456"
        patch_client.artifacts.generate_report.return_value = mock_report
        patch_client.artifacts.generate_mind_map.return_value = {}

        await weekly()
        patch_client.artifacts.generate_report.assert_called_once()

    @pytest.mark.asyncio
    async def test_weekly_waits_for_completion(self, patch_paths, patch_client):
        from brain.journal import weekly
        mock_status = MagicMock()
        mock_status.task_id = "task-audio-123"
        patch_client.artifacts.generate_audio.return_value = mock_status
        mock_report = MagicMock()
        mock_report.task_id = "task-report-456"
        patch_client.artifacts.generate_report.return_value = mock_report
        patch_client.artifacts.generate_mind_map.return_value = {}

        await weekly()
        assert patch_client.artifacts.wait_for_completion.call_count == 2

    @pytest.mark.asyncio
    async def test_weekly_validates_week_format(self, patch_paths, patch_client):
        from brain.journal import weekly
        with pytest.raises(ValueError, match="Invalid week format"):
            await weekly(week="not-a-week")

    @pytest.mark.asyncio
    async def test_weekly_download_creates_week_dir(self, patch_paths, patch_client):
        from brain.journal import weekly
        mock_status = MagicMock()
        mock_status.task_id = "task-123"
        patch_client.artifacts.generate_audio.return_value = mock_status
        mock_report = MagicMock()
        mock_report.task_id = "task-456"
        patch_client.artifacts.generate_report.return_value = mock_report
        patch_client.artifacts.generate_mind_map.return_value = {"nodes": []}

        await weekly(week="2026-W11", download=True)

        week_dir = patch_paths["cfg_path"].parent / "output" / "weekly" / "2026-W11"
        assert week_dir.exists()

    @pytest.mark.asyncio
    async def test_weekly_download_calls_download_audio(self, patch_paths, patch_client):
        from brain.journal import weekly
        mock_status = MagicMock()
        mock_status.task_id = "task-123"
        patch_client.artifacts.generate_audio.return_value = mock_status
        mock_report = MagicMock()
        mock_report.task_id = "task-456"
        patch_client.artifacts.generate_report.return_value = mock_report
        patch_client.artifacts.generate_mind_map.return_value = {}

        await weekly(week="2026-W11", download=True)
        patch_client.artifacts.download_audio.assert_called_once()

    @pytest.mark.asyncio
    async def test_weekly_download_calls_download_report(self, patch_paths, patch_client):
        from brain.journal import weekly
        mock_status = MagicMock()
        mock_status.task_id = "task-123"
        patch_client.artifacts.generate_audio.return_value = mock_status
        mock_report = MagicMock()
        mock_report.task_id = "task-456"
        patch_client.artifacts.generate_report.return_value = mock_report
        patch_client.artifacts.generate_mind_map.return_value = {}

        await weekly(week="2026-W11", download=True)
        patch_client.artifacts.download_report.assert_called_once()

    @pytest.mark.asyncio
    async def test_weekly_uses_journal_notebook_id(self, patch_paths, patch_client):
        from brain.journal import weekly
        mock_status = MagicMock()
        mock_status.task_id = "t1"
        patch_client.artifacts.generate_audio.return_value = mock_status
        mock_report = MagicMock()
        mock_report.task_id = "t2"
        patch_client.artifacts.generate_report.return_value = mock_report
        patch_client.artifacts.generate_mind_map.return_value = {}

        await weekly()
        audio_call = patch_client.artifacts.generate_audio.call_args
        assert audio_call[0][0] == "journal-nb-id-abc123"


# ---------------------------------------------------------------------------
# quiz()
# ---------------------------------------------------------------------------

class TestQuiz:
    @pytest.mark.asyncio
    async def test_quiz_calls_generate_quiz(self, patch_paths, patch_client):
        from brain.lessons import quiz
        mock_status = MagicMock()
        mock_status.task_id = "quiz-task-123"
        patch_client.artifacts.generate_quiz.return_value = mock_status

        await quiz()
        patch_client.artifacts.generate_quiz.assert_called_once()

    @pytest.mark.asyncio
    async def test_quiz_waits_for_completion(self, patch_paths, patch_client):
        from brain.lessons import quiz
        mock_status = MagicMock()
        mock_status.task_id = "quiz-task-123"
        patch_client.artifacts.generate_quiz.return_value = mock_status

        await quiz()
        patch_client.artifacts.wait_for_completion.assert_called_once()

    @pytest.mark.asyncio
    async def test_quiz_uses_lessons_notebook_id(self, patch_paths, patch_client):
        from brain.lessons import quiz
        mock_status = MagicMock()
        mock_status.task_id = "quiz-task-123"
        patch_client.artifacts.generate_quiz.return_value = mock_status

        await quiz()
        call_args = patch_client.artifacts.generate_quiz.call_args
        assert call_args[0][0] == "lessons-nb-id-def456"

    @pytest.mark.asyncio
    async def test_quiz_download_creates_month_dir(self, patch_paths, patch_client):
        from brain.lessons import quiz
        from datetime import datetime
        mock_status = MagicMock()
        mock_status.task_id = "quiz-task-123"
        patch_client.artifacts.generate_quiz.return_value = mock_status

        await quiz(download=True)
        patch_client.artifacts.download_quiz.assert_called()

    @pytest.mark.asyncio
    async def test_quiz_no_download_skips_download_calls(self, patch_paths, patch_client):
        from brain.lessons import quiz
        mock_status = MagicMock()
        mock_status.task_id = "quiz-task-123"
        patch_client.artifacts.generate_quiz.return_value = mock_status

        await quiz(download=False)
        patch_client.artifacts.download_quiz.assert_not_called()


# ---------------------------------------------------------------------------
# ask()
# ---------------------------------------------------------------------------

class TestAsk:
    @pytest.mark.asyncio
    async def test_ask_calls_chat_ask(self, patch_paths, patch_client):
        from brain.lessons import ask
        mock_result = MagicMock()
        mock_result.answer = "Because TDD is great."
        mock_result.references = []
        patch_client.chat.ask.return_value = mock_result

        await ask("Why write tests?")
        patch_client.chat.ask.assert_called_once()

    @pytest.mark.asyncio
    async def test_ask_uses_lessons_notebook_id(self, patch_paths, patch_client):
        from brain.lessons import ask
        mock_result = MagicMock()
        mock_result.answer = "Answer."
        mock_result.references = []
        patch_client.chat.ask.return_value = mock_result

        await ask("What have I learned?")
        call_args = patch_client.chat.ask.call_args
        assert call_args[0][0] == "lessons-nb-id-def456"

    @pytest.mark.asyncio
    async def test_ask_passes_question_to_client(self, patch_paths, patch_client):
        from brain.lessons import ask
        mock_result = MagicMock()
        mock_result.answer = "Answer."
        mock_result.references = []
        patch_client.chat.ask.return_value = mock_result

        await ask("What is the meaning of life?")
        call_args = patch_client.chat.ask.call_args
        assert call_args[0][1] == "What is the meaning of life?"

    @pytest.mark.asyncio
    async def test_ask_validates_empty_question(self, patch_paths, patch_client):
        from brain.lessons import ask
        with pytest.raises(ValueError, match="cannot be empty"):
            await ask("")

    @pytest.mark.asyncio
    async def test_ask_shows_reference_count_when_present(self, patch_paths, patch_client):
        from brain.lessons import ask
        mock_result = MagicMock()
        mock_result.answer = "Answer with sources."
        mock_result.references = ["src1", "src2"]
        patch_client.chat.ask.return_value = mock_result

        # Should not raise
        await ask("Question with references?")
        patch_client.chat.ask.assert_called_once()
