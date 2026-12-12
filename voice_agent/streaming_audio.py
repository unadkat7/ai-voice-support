"""Continuous microphone capture as small PCM audio frames."""

import asyncio
import time
from dataclasses import dataclass

import sounddevice as sd


SAMPLE_RATE = 16_000
FRAME_MS = 20
SAMPLES_PER_FRAME = SAMPLE_RATE * FRAME_MS // 1_000


@dataclass(frozen=True)
class AudioFrame:
    """One mono, signed 16-bit PCM microphone frame."""

    pcm: bytes
    captured_at_ns: int
    sample_rate: int = SAMPLE_RATE
    channels: int = 1


class MicrophoneFrameStream:
    """Bridge PortAudio's callback thread to an asyncio frame queue."""

    def __init__(self, max_queue_frames: int = 100) -> None:
        if max_queue_frames < 1:
            raise ValueError("max_queue_frames must be positive")
        self.frames: asyncio.Queue[AudioFrame] = asyncio.Queue(maxsize=max_queue_frames)
        self.dropped_frames = 0
        self.input_overflows = 0
        self._stream: sd.InputStream | None = None
        self._loop: asyncio.AbstractEventLoop | None = None

    async def __aenter__(self) -> "MicrophoneFrameStream":
        self._loop = asyncio.get_running_loop()

        def on_audio(indata, frame_count, time_info, status) -> None:
            # PortAudio runs this on a separate thread. Keep it short.
            frame = AudioFrame(indata.tobytes(), time.monotonic_ns())
            self._loop.call_soon_threadsafe(self._enqueue, frame, bool(status.input_overflow))

        self._stream = sd.InputStream(
            samplerate=SAMPLE_RATE,
            channels=1,
            dtype="int16",
            blocksize=SAMPLES_PER_FRAME,
            callback=on_audio,
        )
        self._stream.start()
        return self

    async def __aexit__(self, exc_type, exc, tb) -> None:
        if self._stream is not None:
            self._stream.stop()
            self._stream.close()
            self._stream = None

    def _enqueue(self, frame: AudioFrame, overflowed: bool) -> None:
        if overflowed:
            self.input_overflows += 1
        if self.frames.full():
            self.frames.get_nowait()  # Discard stale audio to stay close to live time.
            self.dropped_frames += 1
        self.frames.put_nowait(frame)
