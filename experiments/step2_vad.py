"""Inspect Silero speech probabilities from the live microphone."""

import argparse
import asyncio
import time

from voice_agent.streaming_audio import MicrophoneFrameStream
from voice_agent.vad import SileroVad


async def inspect_vad(seconds: float, threshold: float) -> None:
    detector = SileroVad(threshold=threshold)
    windows = 0
    speech_windows = 0
    highest_probability = 0.0
    last_report = 0.0

    async with MicrophoneFrameStream() as microphone:
        started = time.monotonic()
        print("Speak and pause. Silero probabilities above the threshold mean speech.")
        while time.monotonic() - started < seconds:
            frame = await asyncio.wait_for(microphone.frames.get(), timeout=2)
            for result in detector.feed(frame):
                windows += 1
                speech_windows += int(result.is_speech)
                highest_probability = max(highest_probability, result.probability)
                if result.end_seconds - last_report >= 0.5:
                    print(
                        f"t={result.end_seconds:4.1f}s "
                        f"speech={result.is_speech!s:5} "
                        f"probability={result.probability:.3f} "
                        f"inference={result.inference_ms:.2f}ms"
                    )
                    last_report = result.end_seconds

        print(
            f"Done: {windows} VAD windows; speech={speech_windows}; "
            f"peak_probability={highest_probability:.3f}; "
            f"dropped_capture_frames={microphone.dropped_frames}; "
            f"input_overflows={microphone.input_overflows}"
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Inspect live Silero VAD results")
    parser.add_argument("--seconds", type=float, default=8.0)
    parser.add_argument("--threshold", type=float, default=0.5)
    args = parser.parse_args()
    if args.seconds <= 0:
        parser.error("--seconds must be positive")
    asyncio.run(inspect_vad(args.seconds, args.threshold))
