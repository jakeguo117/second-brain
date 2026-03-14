"""Create 3 notebooks in NotebookLM, save IDs to config.json."""

from .config import CONFIG_PATH, BrainConfig, save_config, ensure_dirs, console
from .client import get_client, rate_limit

NOTEBOOK_NAMES = {
    "journal": "Second Brain: Daily Journal",
    "lessons": "Second Brain: Lessons Learned",
    "library": "Second Brain: Content Library",
}


async def run_setup() -> BrainConfig:
    """Create 3 notebooks and save config.

    If creation partially fails, saves whatever was created so
    setup can be resumed without creating duplicate notebooks.
    """
    if CONFIG_PATH.exists():
        console.print("[yellow]Already set up. Delete config.json to re-run setup.[/yellow]")
        raise SystemExit(1)

    ensure_dirs()

    notebook_ids = {}

    async with get_client() as client:
        console.print("[bold]Creating notebooks...[/bold]")

        try:
            journal = await client.notebooks.create(NOTEBOOK_NAMES["journal"])
            notebook_ids["journal"] = journal.id
            console.print(f"  ✓ Created: {NOTEBOOK_NAMES['journal']} ({journal.id[:12]}...)")
            await rate_limit()

            lessons = await client.notebooks.create(NOTEBOOK_NAMES["lessons"])
            notebook_ids["lessons"] = lessons.id
            console.print(f"  ✓ Created: {NOTEBOOK_NAMES['lessons']} ({lessons.id[:12]}...)")
            await rate_limit()

            library = await client.notebooks.create(NOTEBOOK_NAMES["library"])
            notebook_ids["library"] = library.id
            console.print(f"  ✓ Created: {NOTEBOOK_NAMES['library']} ({library.id[:12]}...)")

        except Exception as e:
            # Save partial config so user doesn't end up with orphaned notebooks
            if notebook_ids:
                partial = BrainConfig(
                    journal_notebook_id=notebook_ids.get("journal", ""),
                    lessons_notebook_id=notebook_ids.get("lessons", ""),
                    library_notebook_id=notebook_ids.get("library", ""),
                )
                save_config(partial)
                console.print(
                    f"\n[red]Setup failed after creating {len(notebook_ids)} notebook(s): {e}[/red]"
                )
                console.print(
                    "[yellow]Partial config saved. Delete config.json and re-run setup, "
                    "or manually add missing notebook IDs.[/yellow]"
                )
            else:
                console.print(f"\n[red]Setup failed: {e}[/red]")
            raise SystemExit(1)

    config = BrainConfig(
        journal_notebook_id=notebook_ids["journal"],
        lessons_notebook_id=notebook_ids["lessons"],
        library_notebook_id=notebook_ids["library"],
    )
    save_config(config)
    console.print("\n[green bold]✓ Second Brain ready![/green bold]")
    console.print("Try: [cyan]brain dump 'Hello, second brain!'[/cyan]")
    return config
