from voice_agent.audio import record_and_play
from voice_agent.llm import generate_response
from voice_agent.stt import transcribe_audio


if __name__ == "__main__":
    audio_path = record_and_play()
    print("Transcribing...")
    transcript = transcribe_audio(audio_path)
    print(f"You: {transcript}")
    print("Generating reply...")
    print(f"Agent: {generate_response(transcript)}")
