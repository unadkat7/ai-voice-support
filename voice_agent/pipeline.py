"""Orchestrate one spoken customer-support turn."""

from voice_agent.audio import record_audio
from voice_agent.llm import generate_response
from voice_agent.stt import transcribe_audio
from voice_agent.tts import play_wav, synthesize_speech


def run_pipeline() -> str:
    """Record, transcribe, answer, synthesize, and play one reply."""
    audio_path = record_audio()

    print("Transcribing...")
    user_text = transcribe_audio(audio_path)
    print(f"You: {user_text}")

    print("Generating reply...")
    response = generate_response(user_text)
    print(f"Agent: {response}")

    print("Generating speech...")
    speech_path = synthesize_speech(response)
    print(f"Saved speech to {speech_path}")
    play_wav(speech_path)
    return response
