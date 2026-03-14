"""Shared async client wrapper with rate limiting."""

import asyncio
from contextlib import asynccontextmanager
from notebooklm import NotebookLMClient

RATE_LIMIT_DELAY = 2.0  # seconds between API calls


def run_async(coro):
    """Run async coroutine from sync context."""
    return asyncio.run(coro)


@asynccontextmanager
async def get_client():
    """Get authenticated NotebookLM client.

    Usage:
        async with get_client() as client:
            notebooks = await client.notebooks.list()
    """
    async with await NotebookLMClient.from_storage() as client:
        yield client


async def rate_limit():
    """Sleep for rate limit delay between API calls."""
    await asyncio.sleep(RATE_LIMIT_DELAY)
