"""Batch speech recognition with the Gemini API and a LiveKit STT interface."""

import io
import wave
from uuid import uuid4

from google import genai
from google.genai import types
from livekit import rtc
from livekit.agents import stt
from livekit.agents.types import APIConnectOptions, NOT_GIVEN, NotGivenOr
from livekit.agents.utils import AudioBuffer


class GeminiSTT(stt.STT):
    def __init__(self, *, api_key: str, model: str) -> None:
        super().__init__(capabilities=stt.STTCapabilities(streaming=False, interim_results=False))
        self._model = model
        self._client = genai.Client(api_key=api_key)

    @property
    def model(self) -> str:
        return self._model

    @property
    def provider(self) -> str:
        return "gemini"

    async def _recognize_impl(
        self,
        buffer: AudioBuffer,
        *,
        language: NotGivenOr[str] = NOT_GIVEN,
        conn_options: APIConnectOptions,
    ) -> stt.SpeechEvent:
        frame = rtc.combine_audio_frames(buffer) if isinstance(buffer, list) else buffer
        with io.BytesIO() as output:
            with wave.open(output, "wb") as wav:
                wav.setnchannels(frame.num_channels)
                wav.setsampwidth(2)
                wav.setframerate(frame.sample_rate)
                wav.writeframes(bytes(frame.data))
            audio = output.getvalue()

        response = await self._client.aio.models.generate_content(
            model=self._model,
            contents=[
                types.Part.from_bytes(data=audio, mime_type="audio/wav"),
                "Transcribe the speech exactly. Return only the spoken words. "
                "If there is no intelligible speech, return an empty response.",
            ],
        )
        transcript = (response.text or "").strip()
        return stt.SpeechEvent(
            type=stt.SpeechEventType.FINAL_TRANSCRIPT,
            request_id=str(uuid4()),
            alternatives=[stt.SpeechData(language="en", text=transcript)],
        )

    async def aclose(self) -> None:
        await self._client.aio.aclose()
        self._client.close()
