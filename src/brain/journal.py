"""Journal capture + weekly generation."""

import json
import re
from datetime import datetime, date
from pathlib import Path
from notebooklm.types import AudioFormat, ReportFormat
from .config import (
    load_config, JOURNAL_DIR, WEEKLY_DIR, ensure_dirs,
    console, validate_text, validate_week, _write_file,
)
from .client import get_client, rate_limit


def _make_filename() -> str:
    """Generate timestamped filename like 2026-03-13_143022."""
    return datetime.now().strftime("%Y-%m-%d_%H%M%S")


def _get_current_week() -> str:
    """Get current ISO week string like 2026-W11."""
    today = date.today()
    return f"{today.isocalendar()[0]}-W{today.isocalendar()[1]:02d}"


def _build_frontmatter(tags: list[str], synced: bool) -> str:
    """Build YAML frontmatter string."""
    return (
        f"---\n"
        f"date: {datetime.now().isoformat()}\n"
        f"tags: {json.dumps(tags)}\n"
        f"synced: {'true' if synced else 'false'}\n"
        f"---\n\n"
    )


def _parse_frontmatter(content: str) -> tuple[dict, str]:
    """Parse YAML frontmatter from a markdown file.

    Returns (metadata_dict, body_text). Handles body text that
    contains '---' without breaking.
    """
    match = re.match(r"^---\n(.*?)\n---\n\n?(.*)", content, re.DOTALL)
    if not match:
        return {}, content

    meta_str = match.group(1)
    body = match.group(2)

    metadata = {}
    for line in meta_str.split("\n"):
        if ": " in line:
            key, value = line.split(": ", 1)
            key = key.strip()
            if value == "true":
                metadata[key] = True
            elif value == "false":
                metadata[key] = False
            elif value.startswith("["):
                metadata[key] = json.loads(value)
            else:
                metadata[key] = value
    return metadata, body


def _write_entry(filepath: Path, tags: list[str], synced: bool, text: str) -> None:
    """Write a journal entry with frontmatter."""
    frontmatter = _build_frontmatter(tags, synced)
    _write_file(filepath, frontmatter + text)


async def dump(text: str, tags: list[str] | None = None) -> None:
    """Save journal entry locally and upload to NotebookLM."""
    validate_text(text, "Journal entry")
    config = load_config()
    ensure_dirs()

    filename = _make_filename()
    tags_list = tags or []
    filepath = JOURNAL_DIR / f"{filename}.md"

    # Write with synced=false first (flip to true only after successful upload)
    _write_entry(filepath, tags_list, synced=False, text=text)

    title = f"Journal {datetime.now().strftime('%Y-%m-%d %H:%M')}"
    try:
        async with get_client() as client:
            await client.sources.add_text(
                config.journal_notebook_id, title, text
            )
            # Upload succeeded — mark as synced
            _write_entry(filepath, tags_list, synced=True, text=text)
            console.print(f"[green]✓ Saved + uploaded:[/green] {filepath.name}")
    except Exception as e:
        console.print(f"[yellow]⚠ Saved locally (upload failed: {e})[/yellow]")


async def weekly(week: str | None = None, download: bool = False) -> None:
    """Generate weekly content from journal entries."""
    config = load_config()

    if week:
        validate_week(week)
    week_str = week or _get_current_week()

    async with get_client() as client:
        nb_id = config.journal_notebook_id

        console.print(f"[bold]Generating weekly content for {week_str}...[/bold]")

        # 1. Generate audio podcast (async)
        console.print("  Generating podcast...")
        audio_status = await client.artifacts.generate_audio(
            nb_id,
            instructions="Create an engaging weekly reflection podcast summarizing the journal entries. Make it conversational and insightful.",
            audio_format=AudioFormat.DEEP_DIVE,
        )
        await rate_limit()

        # 2. Generate mind map (synchronous - returns immediately)
        console.print("  Generating mind map...")
        mind_map_data = await client.artifacts.generate_mind_map(nb_id)
        await rate_limit()

        # 3. Generate summary report (async)
        console.print("  Generating summary report...")
        report_status = await client.artifacts.generate_report(
            nb_id,
            report_format=ReportFormat.BRIEFING_DOC,
        )

        # Wait for async artifacts
        console.print("  Waiting for generation to complete...")
        await client.artifacts.wait_for_completion(nb_id, audio_status.task_id, timeout=600)
        await client.artifacts.wait_for_completion(nb_id, report_status.task_id, timeout=600)

        console.print("[green]✓ All content generated![/green]")

        if download:
            week_dir = WEEKLY_DIR / week_str
            week_dir.mkdir(parents=True, exist_ok=True)

            audio_path = str(week_dir / "podcast.mp4")
            await client.artifacts.download_audio(nb_id, audio_path)
            console.print(f"  Downloaded: {audio_path}")

            mindmap_path = week_dir / "mindmap.json"
            _write_file(mindmap_path, json.dumps(mind_map_data, indent=2, ensure_ascii=False))
            console.print(f"  Saved: {mindmap_path}")

            report_path = str(week_dir / "summary.md")
            await client.artifacts.download_report(nb_id, report_path)
            console.print(f"  Downloaded: {report_path}")

            console.print(f"\n[green bold]✓ Weekly content saved to {week_dir}[/green bold]")
