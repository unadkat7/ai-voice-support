"""Generate and play a spoken reply with the Gemini TTS API."""

import base64
import io
import os
import wave
from pathlib import Path

import numpy as np
import sounddevice as sd
from dotenv import load_dotenv
from google import genai


def synthesize_speech(text: str, output_path: str | Path = "output.wav") -> Path:
    """Send text to Gemini TTS and save the returned WAV file."""
    if not text.strip():
        raise ValueError("Cannot synthesize empty text.")

    load_dotenv()
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise RuntimeError("Set GEMINI_API_KEY in .env before running TTS.")

    client = genai.Client(api_key=api_key, http_options={"api_version": "v1beta"})
    try:
        interaction = client.interactions.create(
            model=os.getenv("GEMINI_TTS_MODEL", "gemini-3.8-flash-lite-tts"),
            input=[{
                "type": "user_input",
                "content": [{"type": "text", "text": text}],
            }],
            response_format={"type": "audio"},
            generation_config={
                "speech_config": [{"voice": os.getenv("GEMINI_TTS_VOICE", "Kore")}],
            },
        )
        audio_data = interaction.output_audio
        if audio_data is None or not audio_data.data:
            raise RuntimeError("Gemini TTS returned no audio.")
        wav_bytes = base64.b64decode(audio_data.data)
    finally:
        client.close()

    # Non-streaming Gemini TTS returns a complete WAV file.
    with wave.open(io.BytesIO(wav_bytes), "rb") as wav_file:
        if wav_file.getnframes() == 0:
            raise RuntimeError("Gemini TTS returned an empty WAV file.")

    output_path = Path(output_path)
    output_path.write_bytes(wav_bytes)
    return output_path


def play_wav(audio_path: str | Path) -> None:
    """Play a WAV file through the default speaker."""
    with wave.open(str(audio_path), "rb") as wav_file:
        if wav_file.getsampwidth() != 2 or wav_file.getcomptype() != "NONE":
            raise ValueError("Expected uncompressed 16-bit PCM audio.")
        sample_rate = wav_file.getframerate()
        channels = wav_file.getnchannels()
        audio = np.frombuffer(
            wav_file.readframes(wav_file.getnframes()), dtype="<i2"
        )
    if channels > 1:
        audio = audio.reshape(-1, channels)
    sd.play(audio, samplerate=sample_rate)
    sd.wait()


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Generate and play a spoken reply")
    parser.add_argument("text", help="Text to speak")
    args = parser.parse_args()
    path = synthesize_speech(args.text)
    print(f"Saved speech to {path}")
    play_wav(path)
