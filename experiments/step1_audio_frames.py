"""Inspect live microphone frames without running the voice agent."""

import argparse
import asyncio
import time

import numpy as np

from voice_agent.streaming_audio import FRAME_MS, SAMPLES_PER_FRAME, MicrophoneFrameStream


async def inspect_frames(seconds: float) -> None:
    count = 0
    peak_rms = 0
    async with MicrophoneFrameStream() as microphone:
        started = time.monotonic()
        print(f"Capturing 16 kHz mono PCM in {FRAME_MS} ms frames. Speak now...")
        while time.monotonic() - started < seconds:
            frame = await asyncio.wait_for(microphone.frames.get(), timeout=2)
            if len(frame.pcm) != SAMPLES_PER_FRAME * 2:
                raise RuntimeError(f"Unexpected frame size: {len(frame.pcm)} bytes")
            count += 1
            samples = np.frombuffer(frame.pcm, dtype="<i2").astype(np.float64)
            peak_rms = max(peak_rms, float(np.sqrt(np.mean(samples * samples))))
            if count % 50 == 0:
                print(f"frames={count}, latest_bytes={len(frame.pcm)}, peak_rms={peak_rms}")
        print(
            f"Done: {count} frames; dropped={microphone.dropped_frames}; "
            f"input_overflows={microphone.input_overflows}; peak_rms={peak_rms}"
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Inspect continuous microphone frames")
    parser.add_argument("--seconds", type=float, default=5.0)
    args = parser.parse_args()
    if args.seconds <= 0:
        parser.error("--seconds must be positive")
    asyncio.run(inspect_frames(args.seconds))
