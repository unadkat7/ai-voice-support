"""Turn endpointing built on the continuous microphone and Silero VAD."""

from collections import deque
from dataclasses import dataclass

from voice_agent.streaming_audio import AudioFrame, FRAME_MS, SAMPLE_RATE
from voice_agent.vad import SileroVad


@dataclass(frozen=True)
class SpeechTurn:
    pcm: bytes
    sample_rate: int = SAMPLE_RATE

    @property
    def duration_seconds(self) -> float:
        return len(self.pcm) / (2 * self.sample_rate)


class TurnDetector:
    """Collect speech with pre-roll and emit it after sustained silence."""

    def __init__(
        self,
        vad: SileroVad | None = None,
        silence_ms: int = 640,
        min_speech_ms: int = 160,
        preroll_ms: int = 200,
        max_turn_seconds: int = 30,
    ) -> None:
        self.vad = vad or SileroVad()
        if min(silence_ms, min_speech_ms, preroll_ms, max_turn_seconds) <= 0:
            raise ValueError("Turn timing values must be positive")
        self.silence_windows = max(1, round(silence_ms / 32))
        self.min_speech_windows = max(1, round(min_speech_ms / 32))
        self.max_bytes = max_turn_seconds * SAMPLE_RATE * 2
        self.preroll = deque(maxlen=max(1, round(preroll_ms / FRAME_MS)))
        self._active = False
        self._speech_windows = 0
        self._silence_windows = 0
        self._chunks: list[bytes] = []
        self._bytes = 0

    def feed(self, frame: AudioFrame) -> SpeechTurn | None:
        """Consume one capture frame and possibly return a complete turn."""
        if frame.sample_rate != SAMPLE_RATE or frame.channels != 1:
            raise ValueError("TurnDetector requires 16 kHz mono frames")
        if self._active:
            self._chunks.append(frame.pcm)
            self._bytes += len(frame.pcm)
        else:
            self.preroll.append(frame.pcm)

        for result in self.vad.feed(frame):
            if result.is_speech:
                self._speech_windows += 1
                self._silence_windows = 0
                if not self._active and self._speech_windows >= self.min_speech_windows:
                    self._active = True
                    self._chunks = list(self.preroll)
                    self._bytes = sum(map(len, self._chunks))
                    self.preroll.clear()
            elif self._active:
                self._silence_windows += 1
                if self._silence_windows >= self.silence_windows:
                    return self._finish()
            else:
                self._speech_windows = 0

        if self._active and self._bytes >= self.max_bytes:
            return self._finish()
        return None

    def _finish(self) -> SpeechTurn:
        turn = SpeechTurn(b"".join(self._chunks))
        self._active = False
        self._speech_windows = 0
        self._silence_windows = 0
        self._chunks = []
        self._bytes = 0
        self.preroll.clear()
        return turn
