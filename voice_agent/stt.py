"""Transcribe a WAV recording locally with Faster Whisper."""

from pathlib import Path

from faster_whisper import WhisperModel


def transcribe_audio(audio_path: str | Path = "input.wav") -> str:
    """Return the speech recognized in an audio file."""
    audio_path = Path(audio_path)
    if not audio_path.is_file():
        raise FileNotFoundError(f"Audio file not found: {audio_path}")

    model = WhisperModel(
        "base",
        device="cpu",
        compute_type="int8",
        download_root=str(Path(__file__).resolve().parent.parent / ".models"),
    )
    segments, _ = model.transcribe(str(audio_path))
    return " ".join(segment.text.strip() for segment in segments).strip()


if __name__ == "__main__":
    print(transcribe_audio())
