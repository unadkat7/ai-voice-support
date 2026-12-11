from voice_agent.audio import record_and_play
from voice_agent.llm import generate_response
from voice_agent.stt import transcribe_audio
from voice_agent.tts import play_wav, synthesize_speech


if __name__ == "__main__":
    audio_path = record_and_play()
    print("Transcribing...")
    transcript = transcribe_audio(audio_path)
    print(f"You: {transcript}")
    print("Generating reply...")
    reply = generate_response(transcript)
    print(f"Agent: {reply}")
    print("Generating speech...")
    output_path = synthesize_speech(reply)
    print(f"Saved speech to {output_path}")
    play_wav(output_path)
