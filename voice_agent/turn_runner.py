"""Run one turn at a time without blocking microphone capture."""

import asyncio
from collections.abc import Awaitable, Callable

from voice_agent.turns import SpeechTurn


class TurnRunner:
    def __init__(self, process: Callable[[SpeechTurn], Awaitable[None]]) -> None:
        self._process = process
        self._task: asyncio.Task[None] | None = None

    async def submit(self, turn: SpeechTurn) -> None:
        """Cancel prior turn work and start processing the latest turn."""
        await self.cancel()
        self._task = asyncio.create_task(self._process(turn))

    async def cancel(self) -> None:
        if self._task is not None and not self._task.done():
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
        self._task = None

    async def wait(self) -> None:
        if self._task is not None:
            await self._task
