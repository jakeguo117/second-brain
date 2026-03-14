"""Click CLI entry point. Bridges sync Click to async functions."""

import click
from .client import run_async
from .config import ensure_dirs, validate_tags


@click.group()
def main():
    """Second Brain — Your personal knowledge system powered by NotebookLM."""
    ensure_dirs()


@main.command()
def setup():
    """Create notebooks in NotebookLM (one-time setup)."""
    from .setup import run_setup
    run_async(run_setup())


@main.command()
@click.argument("text", required=False)
@click.option("--tags", "-t", help="Comma-separated tags")
def dump(text, tags):
    """Capture a journal entry.

    Examples:
        brain dump "Today I learned about async Python"
        brain dump "Big insight" --tags "coding,python"
    """
    if not text:
        click.echo("Usage: brain dump \"your thought here\"")
        return
    tag_list = validate_tags([t.strip() for t in tags.split(",")] if tags else None)
    from .journal import dump as journal_dump
    run_async(journal_dump(text, tag_list))


@main.command()
@click.argument("text", required=False)
@click.option("--category", "-c", default=None, help="Lesson category (e.g., coding, life, trading)")
@click.option("--tags", "-t", help="Comma-separated tags")
def learn(text, category, tags):
    """Capture a lesson learned.

    Examples:
        brain learn "Always validate inputs" --category coding
        brain learn "Patience beats timing" -c trading -t "stocks,mindset"
    """
    if not text:
        click.echo("Usage: brain learn \"your lesson here\"")
        return
    tag_list = validate_tags([t.strip() for t in tags.split(",")] if tags else None)
    from .lessons import learn as lessons_learn
    run_async(lessons_learn(text, category, tag_list))


@main.command()
@click.argument("question")
def ask(question):
    """Ask a question against your lessons.

    Examples:
        brain ask "What mistakes do I keep repeating?"
        brain ask "What have I learned about API design?"
    """
    from .lessons import ask as lessons_ask
    run_async(lessons_ask(question))


@main.command()
@click.argument("url")
@click.option("--tags", "-t", help="Comma-separated tags")
def save(url, tags):
    """Save a YouTube video or article to your content library.

    Examples:
        brain save "https://youtube.com/watch?v=abc123"
        brain save "https://example.com/article" --tags "ai,research"
    """
    tag_list = validate_tags([t.strip() for t in tags.split(",")] if tags else None)
    from .library import save as library_save
    run_async(library_save(url, tag_list))


@main.command()
@click.option("--week", "-w", default=None, help="Week to generate for (e.g., 2026-W11)")
@click.option("--download", "-d", is_flag=True, help="Download generated content locally")
def weekly(week, download):
    """Generate weekly podcast + mind map + summary from journal entries.

    Examples:
        brain weekly
        brain weekly --download
        brain weekly -w 2026-W10 --download
    """
    from .journal import weekly as journal_weekly
    run_async(journal_weekly(week, download))


@main.command()
@click.option("--download", "-d", is_flag=True, help="Download quiz locally")
def quiz(download):
    """Generate a quiz from your lessons to test yourself.

    Examples:
        brain quiz
        brain quiz --download
    """
    from .lessons import quiz as lessons_quiz
    run_async(lessons_quiz(download))


@main.group()
def content():
    """Content library commands."""
    pass


@content.command("podcast")
@click.option("--download", "-d", is_flag=True)
def content_podcast(download):
    """Generate a podcast from your content library."""
    from .library import generate
    run_async(generate("podcast", download))


@content.command("summary")
@click.option("--download", "-d", is_flag=True)
def content_summary(download):
    """Generate a summary report from your content library."""
    from .library import generate
    run_async(generate("summary", download))


@content.command("mindmap")
@click.option("--download", "-d", is_flag=True)
def content_mindmap(download):
    """Generate a mind map from your content library."""
    from .library import generate
    run_async(generate("mindmap", download))


@content.command("list")
def content_list():
    """List all saved content."""
    from .library import list_content
    run_async(list_content())


@main.command()
def status():
    """Show Second Brain status and notebook stats."""
    from .config import load_config, JOURNAL_DIR, LESSONS_DIR, CONTENT_INDEX, console
    from rich.table import Table
    import json

    try:
        config = load_config()
    except (FileNotFoundError, ValueError) as e:
        console.print(f"[red]{e}[/red]")
        return

    # Count local entries
    journal_count = len(list(JOURNAL_DIR.glob("*.md"))) if JOURNAL_DIR.exists() else 0
    lessons_count = len(list(LESSONS_DIR.glob("*.json"))) if LESSONS_DIR.exists() else 0
    content_count = 0
    if CONTENT_INDEX.exists():
        try:
            content_count = len(json.loads(CONTENT_INDEX.read_text()))
        except (json.JSONDecodeError, UnicodeDecodeError):
            console.print("[yellow]⚠ Content index is corrupted. Run 'brain sync' to repair.[/yellow]")

    table = Table(title="Second Brain Status")
    table.add_column("Notebook", style="bold")
    table.add_column("ID", style="dim")
    table.add_column("Local Entries", style="cyan")

    table.add_row("Daily Journal", config.journal_notebook_id[:12] + "...", str(journal_count))
    table.add_row("Lessons Learned", config.lessons_notebook_id[:12] + "...", str(lessons_count))
    table.add_row("Content Library", config.library_notebook_id[:12] + "...", str(content_count))

    console.print(table)


@main.command()
def sync():
    """Re-upload any entries that failed to sync."""
    from .config import load_config, JOURNAL_DIR, LESSONS_DIR, CONTENT_INDEX, console, _write_file
    from .journal import _parse_frontmatter, _build_frontmatter
    import json

    try:
        config = load_config()
    except (FileNotFoundError, ValueError) as e:
        console.print(f"[red]{e}[/red]")
        return

    synced = 0

    async def _sync():
        nonlocal synced
        from .client import get_client

        async with get_client() as client:
            # Sync journal entries
            for f in sorted(JOURNAL_DIR.glob("*.md")):
                file_content = f.read_text()
                metadata, body = _parse_frontmatter(file_content)

                if not metadata.get("synced", True):
                    title = f"Journal {f.stem.replace('_', ' ')}"
                    try:
                        await client.sources.add_text(config.journal_notebook_id, title, body)
                        # Rebuild with synced=true
                        updated_meta = {**metadata, "synced": True}
                        tags = updated_meta.get("tags", [])
                        _write_file(f, _build_frontmatter(tags, synced=True) + body)
                        synced += 1
                        console.print(f"  [green]✓ Synced:[/green] {f.name}")
                    except Exception as e:
                        console.print(f"  [red]✗ Failed:[/red] {f.name}: {e}")

            # Sync lessons
            for f in sorted(LESSONS_DIR.glob("*.json")):
                try:
                    data = json.loads(f.read_text())
                except (json.JSONDecodeError, UnicodeDecodeError):
                    console.print(f"  [red]✗ Corrupt:[/red] {f.name}")
                    continue

                if not data.get("synced", True):
                    formatted = f"Lesson ({data.get('category', 'general')}): {data['text']}"
                    title = f"Lesson {f.stem.replace('_', ' ')}"
                    try:
                        await client.sources.add_text(config.lessons_notebook_id, title, formatted)
                        synced_data = {**data, "synced": True}
                        _write_file(f, json.dumps(synced_data, indent=2, ensure_ascii=False))
                        synced += 1
                        console.print(f"  [green]✓ Synced:[/green] {f.name}")
                    except Exception as e:
                        console.print(f"  [red]✗ Failed:[/red] {f.name}: {e}")

            # Sync content
            if CONTENT_INDEX.exists():
                try:
                    entries = json.loads(CONTENT_INDEX.read_text())
                except (json.JSONDecodeError, UnicodeDecodeError):
                    console.print("[red]✗ Content index corrupted. Cannot sync.[/red]")
                    return

                updated_entries = []
                changed = False
                for entry in entries:
                    if not entry.get("synced", True):
                        try:
                            await client.sources.add_url(config.library_notebook_id, entry["url"])
                            updated_entries.append({**entry, "synced": True})
                            synced += 1
                            changed = True
                            console.print(f"  [green]✓ Synced:[/green] {entry['url'][:50]}")
                        except Exception as e:
                            updated_entries.append(entry)
                            console.print(f"  [red]✗ Failed:[/red] {entry['url'][:50]}: {e}")
                    else:
                        updated_entries.append(entry)

                if changed:
                    from .library import _save_index
                    _save_index(updated_entries)

    run_async(_sync())
    console.print(f"\n[bold]Synced {synced} entries.[/bold]")
