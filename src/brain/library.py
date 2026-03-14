"""Content library — save URLs, generate content on demand."""

import json
import tempfile
from datetime import datetime
from rich.table import Table
from notebooklm.types import AudioFormat, ReportFormat
from .config import (
    load_config, CONTENT_INDEX, CONTENT_OUTPUT_DIR, ensure_dirs,
    console, validate_url, _write_file,
)
from .client import get_client, rate_limit


def _load_index() -> list[dict]:
    """Load content index. Returns empty list on missing or corrupt file."""
    if not CONTENT_INDEX.exists():
        return []
    try:
        data = json.loads(CONTENT_INDEX.read_text())
        if not isinstance(data, list):
            console.print("[yellow]⚠ Content index is malformed, starting fresh.[/yellow]")
            return []
        return data
    except (json.JSONDecodeError, UnicodeDecodeError) as e:
        console.print(f"[yellow]⚠ Content index corrupted ({e}), starting fresh.[/yellow]")
        # Back up the corrupt file before overwriting
        backup = CONTENT_INDEX.with_suffix(".json.bak")
        CONTENT_INDEX.rename(backup)
        console.print(f"[dim]  Backup saved: {backup}[/dim]")
        return []


def _save_index(entries: list[dict]) -> None:
    """Save content index atomically (write-to-temp-then-rename)."""
    content = json.dumps(entries, indent=2, ensure_ascii=False)
    # Write to temp file in same directory, then rename for atomicity
    tmp_fd, tmp_path = tempfile.mkstemp(
        dir=CONTENT_INDEX.parent, suffix=".tmp", prefix="index_"
    )
    try:
        with open(tmp_fd, "w") as f:
            f.write(content)
        # Atomic rename on POSIX
        import os
        os.replace(tmp_path, CONTENT_INDEX)
        CONTENT_INDEX.chmod(0o600)
    except Exception:
        # Clean up temp file on failure
        import os
        if os.path.exists(tmp_path):
            os.unlink(tmp_path)
        raise


def _detect_type(url: str) -> str:
    """Detect if URL is YouTube or web article."""
    if "youtube.com" in url or "youtu.be" in url:
        return "youtube"
    return "article"


async def save(url: str, tags: list[str] | None = None) -> None:
    """Save a URL to content library and upload to NotebookLM."""
    validate_url(url)
    config = load_config()
    ensure_dirs()

    url_type = _detect_type(url)
    entry = {
        "url": url,
        "type": url_type,
        "tags": tags or [],
        "added": datetime.now().isoformat(),
        "synced": False,
    }

    # Check for duplicates
    entries = _load_index()
    if any(e["url"] == url for e in entries):
        console.print("[yellow]URL already saved.[/yellow]")
        return

    try:
        async with get_client() as client:
            await client.sources.add_url(config.library_notebook_id, url)
            entry = {**entry, "synced": True}
            console.print(f"[green]✓ Saved {url_type}:[/green] {url}")
    except Exception as e:
        console.print(f"[yellow]⚠ Saved locally (upload failed: {e})[/yellow]")

    entries = [*entries, entry]
    _save_index(entries)


async def generate(artifact_type: str, download: bool = False) -> None:
    """Generate content from the library. artifact_type: podcast, summary, mindmap."""
    config = load_config()
    nb_id = config.library_notebook_id

    async with get_client() as client:
        if artifact_type == "podcast":
            console.print("[bold]Generating podcast from your content library...[/bold]")
            status = await client.artifacts.generate_audio(
                nb_id,
                instructions="Create an engaging podcast discussing the key ideas from this content collection.",
                audio_format=AudioFormat.DEEP_DIVE,
            )
            await client.artifacts.wait_for_completion(nb_id, status.task_id, timeout=600)
            console.print("[green]✓ Podcast generated![/green]")
            if download:
                CONTENT_OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
                path = str(CONTENT_OUTPUT_DIR / f"podcast_{datetime.now().strftime('%Y%m%d')}.mp4")
                await client.artifacts.download_audio(nb_id, path)
                console.print(f"  Downloaded: {path}")

        elif artifact_type == "summary":
            console.print("[bold]Generating summary from your content library...[/bold]")
            status = await client.artifacts.generate_report(
                nb_id, report_format=ReportFormat.BRIEFING_DOC,
            )
            await client.artifacts.wait_for_completion(nb_id, status.task_id, timeout=300)
            console.print("[green]✓ Summary generated![/green]")
            if download:
                CONTENT_OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
                path = str(CONTENT_OUTPUT_DIR / f"summary_{datetime.now().strftime('%Y%m%d')}.md")
                await client.artifacts.download_report(nb_id, path)
                console.print(f"  Downloaded: {path}")

        elif artifact_type == "mindmap":
            console.print("[bold]Generating mind map from your content library...[/bold]")
            mind_map_data = await client.artifacts.generate_mind_map(nb_id)
            console.print("[green]✓ Mind map generated![/green]")
            if download:
                CONTENT_OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
                path = CONTENT_OUTPUT_DIR / f"mindmap_{datetime.now().strftime('%Y%m%d')}.json"
                _write_file(path, json.dumps(mind_map_data, indent=2, ensure_ascii=False))
                console.print(f"  Saved: {path}")

        else:
            console.print(f"[red]Unknown type: {artifact_type}. Use: podcast, summary, mindmap[/red]")
            raise SystemExit(1)


async def list_content() -> None:
    """List all saved content."""
    entries = _load_index()
    if not entries:
        console.print("[dim]No content saved yet. Use 'brain save <url>' to add content.[/dim]")
        return

    table = Table(title=f"Content Library ({len(entries)} items)")
    table.add_column("Type", style="cyan")
    table.add_column("URL", style="white")
    table.add_column("Tags", style="dim")
    table.add_column("Added", style="dim")
    table.add_column("Synced", style="green")

    for entry in entries:
        table.add_row(
            entry["type"],
            entry["url"][:60],
            ", ".join(entry.get("tags", [])),
            entry["added"][:10],
            "✓" if entry.get("synced", True) else "[red]✗[/red]",
        )
    console.print(table)
