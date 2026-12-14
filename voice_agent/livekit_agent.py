"""LiveKit room agent with Gemini speech, Gemini chat, and local Kokoro."""

import asyncio
import os

from dotenv import load_dotenv
from livekit.agents import Agent, AgentServer, AgentSession, cli
from livekit.plugins import google, silero

from voice_agent.gemini_stt import GeminiSTT
from voice_agent.kokoro_tts import KokoroTTS
from voice_agent.livekit_room import local_settings
from voice_agent.llm import SYSTEM_PROMPT
from voice_agent.vad import MODEL_PATH


class SupportAgent(Agent):
    def __init__(self) -> None:
        super().__init__(instructions=SYSTEM_PROMPT)

    async def on_user_turn_completed(self, turn_ctx, new_message) -> None:
        # Keep roughly six user/assistant exchanges plus the system instruction.
        turn_ctx.truncate(max_items=12)


def build_providers() -> dict:
    load_dotenv()
    gemini_key = os.getenv("GEMINI_API_KEY")
    if not gemini_key:
        raise RuntimeError("Set GEMINI_API_KEY in .env for speech recognition and the LLM.")

    return {
        "stt": GeminiSTT(api_key=gemini_key, model=os.getenv("GEMINI_STT_MODEL", os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite"))),
        "llm": google.LLM(model=os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite"), api_key=gemini_key),
        "tts": KokoroTTS(voice=os.getenv("KOKORO_VOICE", "af_heart")),
        "vad": silero.VAD.load(onnx_file_path=MODEL_PATH, force_cpu=True),
    }


def build_session(providers: dict | None = None) -> AgentSession:
    return AgentSession(
        **(providers if providers is not None else build_providers()),
        turn_handling={
            "turn_detection": "vad",
            "endpointing": {"min_delay": 0.64},
            "interruption": {"enabled": True, "mode": "vad", "min_duration": 0.25},
        },
    )


load_dotenv()
url, key, secret = local_settings()
server = AgentServer(
    ws_url=url.replace("http://", "ws://").replace("https://", "wss://"),
    api_key=key,
    api_secret=secret,
    num_idle_processes=0,
)


@server.rtc_session()
async def entrypoint(ctx) -> None:
    # Model and client initialization can take seconds; keep WebRTC's loop responsive.
    providers = await asyncio.to_thread(build_providers)
    session = build_session(providers)
    await session.start(agent=SupportAgent(), room=ctx.room)


if __name__ == "__main__":
    cli.run_app(server)
