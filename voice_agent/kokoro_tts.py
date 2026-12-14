"""Local Kokoro ONNX TTS adapter for LiveKit Agents 1.9.x."""

from pathlib import Path
from uuid import uuid4

import numpy as np
from kokoro_onnx import Kokoro
from livekit.agents import tts
from livekit.agents.types import APIConnectOptions, DEFAULT_API_CONNECT_OPTIONS


MODEL_DIR = Path(__file__).resolve().parent.parent / ".models" / "kokoro"


class KokoroTTS(tts.TTS):
    def __init__(self, voice: str = "af_heart") -> None:
        model = MODEL_DIR / "kokoro-v1.0.int8.onnx"
        voices = MODEL_DIR / "voices-v1.0.bin"
        if not model.is_file() or not voices.is_file():
            raise FileNotFoundError("Kokoro model files are missing; see README.md")
        super().__init__(capabilities=tts.TTSCapabilities(streaming=False), sample_rate=24000, num_channels=1)
        self._engine = Kokoro(str(model), str(voices))
        self.voice = voice

    @property
    def model(self) -> str:
        return "kokoro-v1.0-int8"

    @property
    def provider(self) -> str:
        return "local-kokoro"

    def synthesize(
        self, text: str, *, conn_options: APIConnectOptions = DEFAULT_API_CONNECT_OPTIONS
    ) -> tts.ChunkedStream:
        return _KokoroStream(tts=self, input_text=text, conn_options=conn_options)

    async def aclose(self) -> None:
        self._engine.voices.close()


class _KokoroStream(tts.ChunkedStream):
    async def _run(self, output_emitter: tts.AudioEmitter) -> None:
        engine: KokoroTTS = self._tts
        output_emitter.initialize(
            request_id=str(uuid4()),
            sample_rate=24000,
            num_channels=1,
            mime_type="audio/pcm",
        )
        async for samples, sample_rate in engine._engine.create_stream(
            self._input_text, voice=engine.voice, lang="en-us"
        ):
            if sample_rate != 24000:
                raise RuntimeError(f"Unexpected Kokoro sample rate: {sample_rate}")
            pcm = (np.clip(samples, -1.0, 1.0) * 32767).astype("<i2")
            output_emitter.push(pcm.tobytes())
