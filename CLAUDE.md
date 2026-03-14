# Second Brain

## Overview
CLI tool (`brain`) that captures thoughts, lessons, and content into Google NotebookLM, then generates podcasts, mind maps, quizzes, and summaries.

## Stack
- Python 3.12, Click (CLI), Rich (terminal UI)
- `notebooklm-py` (API client, installed from `../notebooklm-py`)
- Hatchling (build system), uv (package manager)

## Structure
```
src/brain/
├── cli.py       # Click entry point
├── config.py    # Paths, load/save config.json
├── client.py    # Async client wrapper + rate limiting
├── setup.py     # One-time notebook creation
├── journal.py   # Journal capture + weekly generation
├── lessons.py   # Lessons + AI queries + quiz
└── library.py   # Content library (URLs)
```

## Key Commands
```bash
brain setup                          # One-time: create 3 notebooks
brain dump "thought..."              # Journal entry
brain learn "lesson..." -c coding    # Structured lesson
brain ask "question?"                # Query lessons via AI
brain save URL                       # Save URL to library
brain weekly --download              # Generate weekly content
brain quiz --download                # Generate quiz
brain content podcast --download     # Podcast from library
brain status                         # Show stats
brain sync                           # Re-upload failed entries
```

## Dev Setup
```bash
cd ~/Desktop/VibeCoding/app/second-brain
source .venv/bin/activate
uv pip install -e ../notebooklm-py
uv pip install -e .
```

## Shell Alias
```bash
alias brain='~/Desktop/VibeCoding/app/second-brain/.venv/bin/brain'
```

## Architecture Notes
- All NotebookLM calls are async; Click commands bridge via `asyncio.run()`
- Local data saved first, then uploaded — failed uploads marked `synced: false`
- `brain sync` retries any failed uploads
- Auth loaded from `~/.notebooklm/storage_state.json` (set up via `notebooklm login`)
