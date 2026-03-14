"""Paths, load/save config.json, auto-create directories."""

from dataclasses import dataclass
from pathlib import Path
import json
import os
import re
from urllib.parse import urlparse

from rich.console import Console

PROJECT_DIR = Path(__file__).resolve().parent.parent.parent  # second-brain/
CONFIG_PATH = PROJECT_DIR / "config.json"
DATA_DIR = PROJECT_DIR / "data"
OUTPUT_DIR = PROJECT_DIR / "output"

JOURNAL_DIR = DATA_DIR / "journal"
LESSONS_DIR = DATA_DIR / "lessons"
CONTENT_DIR = DATA_DIR / "content"
CONTENT_INDEX = CONTENT_DIR / "index.json"

WEEKLY_DIR = OUTPUT_DIR / "weekly"
MONTHLY_DIR = OUTPUT_DIR / "monthly"
CONTENT_OUTPUT_DIR = OUTPUT_DIR / "content"

# Shared console instance for consistent output
console = Console()

# Input limits
MAX_TEXT_LENGTH = 100_000
MAX_TAG_COUNT = 20
MAX_TAG_LENGTH = 50
ALLOWED_URL_SCHEMES = {"http", "https"}
WEEK_PATTERN = re.compile(r"^\d{4}-W\d{2}$")


@dataclass(frozen=True)
class BrainConfig:
    journal_notebook_id: str
    lessons_notebook_id: str
    library_notebook_id: str


def ensure_dirs() -> None:
    """Create all data/output directories if they don't exist."""
    for d in [JOURNAL_DIR, LESSONS_DIR, CONTENT_DIR, WEEKLY_DIR, MONTHLY_DIR, CONTENT_OUTPUT_DIR]:
        d.mkdir(parents=True, exist_ok=True)


def load_config() -> BrainConfig:
    """Load config from config.json. Raises FileNotFoundError if not set up."""
    if not CONFIG_PATH.exists():
        raise FileNotFoundError("Not set up. Run 'brain setup' first.")
    data = json.loads(CONFIG_PATH.read_text())
    try:
        return BrainConfig(
            journal_notebook_id=data["journal_notebook_id"],
            lessons_notebook_id=data["lessons_notebook_id"],
            library_notebook_id=data["library_notebook_id"],
        )
    except KeyError as e:
        raise ValueError(
            f"Malformed config.json: missing key {e}. "
            "Delete config.json and run 'brain setup' again."
        ) from e


def save_config(config: BrainConfig) -> None:
    """Save config to config.json with restricted permissions."""
    data = {
        "journal_notebook_id": config.journal_notebook_id,
        "lessons_notebook_id": config.lessons_notebook_id,
        "library_notebook_id": config.library_notebook_id,
    }
    CONFIG_PATH.write_text(json.dumps(data, indent=2))
    CONFIG_PATH.chmod(0o600)


def _write_file(path: Path, content: str) -> None:
    """Write content to a file with restricted permissions (owner-only)."""
    path.write_text(content)
    path.chmod(0o600)


def validate_text(text: str, label: str = "Text") -> None:
    """Validate text input length and content."""
    stripped = text.strip()
    if not stripped:
        raise ValueError(f"{label} cannot be empty or whitespace-only.")
    if len(stripped) > MAX_TEXT_LENGTH:
        raise ValueError(
            f"{label} too long ({len(stripped)} chars). "
            f"Maximum is {MAX_TEXT_LENGTH}."
        )


def validate_tags(tags: list[str] | None) -> list[str]:
    """Validate and normalize tags. Returns cleaned tag list."""
    if not tags:
        return []
    if len(tags) > MAX_TAG_COUNT:
        raise ValueError(f"Too many tags ({len(tags)}). Maximum is {MAX_TAG_COUNT}.")
    cleaned = []
    for tag in tags:
        tag = tag.strip()
        if not tag:
            continue
        if len(tag) > MAX_TAG_LENGTH:
            raise ValueError(f"Tag '{tag[:20]}...' too long. Maximum is {MAX_TAG_LENGTH} chars.")
        cleaned.append(tag)
    return cleaned


def validate_url(url: str) -> None:
    """Validate URL scheme and structure."""
    parsed = urlparse(url)
    if parsed.scheme not in ALLOWED_URL_SCHEMES:
        raise ValueError(
            f"Invalid URL scheme '{parsed.scheme}'. Only http/https allowed."
        )
    if not parsed.netloc:
        raise ValueError("URL must have a valid hostname.")


def validate_week(week: str) -> None:
    """Validate week string format (e.g., 2026-W11)."""
    if not WEEK_PATTERN.match(week):
        raise ValueError(
            f"Invalid week format '{week}'. Use YYYY-Www (e.g., 2026-W11)."
        )
