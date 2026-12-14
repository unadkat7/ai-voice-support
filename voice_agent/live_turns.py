"""Asynchronous capture and turn dispatch; provider work plugs in later."""

import asyncio
from collections.abc import Awaitable, Callable

from voice_agent.streaming_audio import MicrophoneFrameStream
from voice_agent.turn_runner import TurnRunner
from voice_agent.turns import SpeechTurn, TurnDetector


async def capture_turns(
    process_turn: Callable[[SpeechTurn], Awaitable[None]],
    stop: asyncio.Event,
) -> None:
    """Keep capturing while completed turns run in cancellable tasks."""
    detector = TurnDetector()
    runner = TurnRunner(process_turn)
    try:
        async with MicrophoneFrameStream() as microphone:
            while not stop.is_set():
                try:
                    frame = await asyncio.wait_for(microphone.frames.get(), timeout=0.1)
                except asyncio.TimeoutError:
                    continue
                turn = detector.feed(frame)
                if turn is not None:
                    await runner.submit(turn)
    finally:
        await runner.cancel()
