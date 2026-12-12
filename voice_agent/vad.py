"""Streaming Silero voice activity detection without a PyTorch dependency."""

import time
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import onnxruntime as ort

from voice_agent.streaming_audio import AudioFrame, SAMPLE_RATE


WINDOW_SAMPLES = 512  # Silero expects 32 ms at 16 kHz.
CONTEXT_SAMPLES = 64
MODEL_PATH = Path(__file__).resolve().parent / "models" / "silero_vad.onnx"


@dataclass(frozen=True)
class VadResult:
    """Speech likelihood for one 32 ms model window."""

    probability: float
    is_speech: bool
    end_seconds: float
    inference_ms: float


class SileroVad:
    """Accumulate capture frames and score 512-sample windows with Silero ONNX."""

    def __init__(self, threshold: float = 0.5, model_path: Path = MODEL_PATH) -> None:
        if not 0.0 < threshold < 1.0:
            raise ValueError("threshold must be between 0 and 1")
        if not model_path.is_file():
            raise FileNotFoundError(f"Silero model not found: {model_path}")

        options = ort.SessionOptions()
        options.inter_op_num_threads = 1
        options.intra_op_num_threads = 1
        self._session = ort.InferenceSession(
            str(model_path), sess_options=options, providers=["CPUExecutionProvider"]
        )
        self.threshold = threshold
        self.reset()

    def reset(self) -> None:
        """Clear model memory before processing a separate audio stream."""
        self._state = np.zeros((2, 1, 128), dtype=np.float32)
        self._context = np.zeros((1, CONTEXT_SAMPLES), dtype=np.float32)
        self._pending = np.empty(0, dtype=np.float32)
        self._processed_samples = 0

    def feed(self, frame: AudioFrame) -> list[VadResult]:
        """Return zero or more VAD results from one microphone frame."""
        if frame.sample_rate != SAMPLE_RATE or frame.channels != 1:
            raise ValueError("SileroVad requires 16 kHz mono audio")
        if len(frame.pcm) % 2:
            raise ValueError("PCM frame must contain whole 16-bit samples")

        samples = np.frombuffer(frame.pcm, dtype="<i2").astype(np.float32) / 32768.0
        self._pending = np.concatenate((self._pending, samples))
        results = []
        while len(self._pending) >= WINDOW_SAMPLES:
            window = self._pending[:WINDOW_SAMPLES]
            self._pending = self._pending[WINDOW_SAMPLES:]
            model_input = np.concatenate((self._context, window[None, :]), axis=1)
            started_ns = time.perf_counter_ns()
            probability_array, self._state = self._session.run(
                None,
                {
                    "input": model_input,
                    "state": self._state,
                    "sr": np.array(SAMPLE_RATE, dtype=np.int64),
                },
            )
            inference_ms = (time.perf_counter_ns() - started_ns) / 1_000_000
            self._context = model_input[:, -CONTEXT_SAMPLES:]
            self._processed_samples += WINDOW_SAMPLES
            probability = float(probability_array[0, 0])
            results.append(
                VadResult(
                    probability=probability,
                    is_speech=probability >= self.threshold,
                    end_seconds=self._processed_samples / SAMPLE_RATE,
                    inference_ms=inference_ms,
                )
            )
        return results
