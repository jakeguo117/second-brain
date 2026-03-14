"""Structured lessons + AI queries + quiz generation."""

import json
from datetime import datetime
from notebooklm.types import QuizDifficulty
from .config import (
    load_config, LESSONS_DIR, MONTHLY_DIR, ensure_dirs,
    console, validate_text, _write_file,
)
from .client import get_client, rate_limit


async def learn(text: str, category: str | None = None, tags: list[str] | None = None) -> None:
    """Save a lesson locally and upload to NotebookLM."""
    validate_text(text, "Lesson")
    config = load_config()
    ensure_dirs()

    timestamp = datetime.now()
    filename = timestamp.strftime("%Y-%m-%d_%H%M%S")

    lesson = {
        "date": timestamp.isoformat(),
        "text": text,
        "category": category or "general",
        "tags": tags or [],
        "synced": False,
    }

    filepath = LESSONS_DIR / f"{filename}.json"
    _write_file(filepath, json.dumps(lesson, indent=2, ensure_ascii=False))

    # Format for NotebookLM (readable text)
    formatted = f"Lesson ({lesson['category']}): {text}"
    if tags:
        formatted += f"\nTags: {', '.join(tags)}"

    title = f"Lesson {timestamp.strftime('%Y-%m-%d')} - {(category or 'general').title()}"

    try:
        async with get_client() as client:
            await client.sources.add_text(config.lessons_notebook_id, title, formatted)
            # Upload succeeded — mark as synced
            synced_lesson = {**lesson, "synced": True}
            _write_file(filepath, json.dumps(synced_lesson, indent=2, ensure_ascii=False))
            console.print("[green]✓ Lesson saved + uploaded[/green]")
    except Exception as e:
        console.print(f"[yellow]⚠ Saved locally (upload failed: {e})[/yellow]")


async def ask(question: str) -> None:
    """Ask a question against the lessons notebook."""
    validate_text(question, "Question")
    config = load_config()

    async with get_client() as client:
        result = await client.chat.ask(config.lessons_notebook_id, question)
        console.print(f"\n[bold]Answer:[/bold]\n{result.answer}")
        if result.references:
            console.print(f"\n[dim]({len(result.references)} sources referenced)[/dim]")


async def quiz(download: bool = False) -> None:
    """Generate a quiz from lessons."""
    config = load_config()

    async with get_client() as client:
        nb_id = config.lessons_notebook_id

        console.print("[bold]Generating quiz from your lessons...[/bold]")
        status = await client.artifacts.generate_quiz(
            nb_id, difficulty=QuizDifficulty.MEDIUM
        )
        await client.artifacts.wait_for_completion(nb_id, status.task_id, timeout=300)
        console.print("[green]✓ Quiz generated![/green]")

        if download:
            month_str = datetime.now().strftime("%Y-%m")
            month_dir = MONTHLY_DIR / month_str
            month_dir.mkdir(parents=True, exist_ok=True)

            quiz_path = str(month_dir / "quiz.json")
            await client.artifacts.download_quiz(nb_id, quiz_path, output_format="json")
            console.print(f"  Downloaded: {quiz_path}")

            quiz_md_path = str(month_dir / "quiz.md")
            await client.artifacts.download_quiz(nb_id, quiz_md_path, output_format="markdown")
            console.print(f"  Downloaded: {quiz_md_path}")
