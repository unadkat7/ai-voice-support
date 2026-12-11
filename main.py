from voice_agent.audio import record_and_play
from voice_agent.stt import transcribe_audio


if __name__ == "__main__":
    audio_path = record_and_play()
    print("Transcribing...")
    print(transcribe_audio(audio_path))
