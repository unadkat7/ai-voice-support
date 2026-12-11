"""Record a short microphone sample."""

from pathlib import Path

import sounddevice as sd
from scipy.io.wavfile import read, write


SAMPLE_RATE = 16_000
DURATION = 5


def record_audio(output_path: str | Path = "input.wav") -> Path:
    """Record five seconds of mono audio and save it as a WAV file."""
    output_path = Path(output_path)

    print("Recording...")
    audio = sd.rec(
        int(DURATION * SAMPLE_RATE),
        samplerate=SAMPLE_RATE,
        channels=1,
        dtype="int16",
    )
    sd.wait()

    write(output_path, SAMPLE_RATE, audio)
    print(f"Saved recording to {output_path}")
    return output_path


def record_and_play(output_path: str | Path = "input.wav") -> Path:
    """Record and echo the input audio for a microphone check."""
    output_path = record_audio(output_path)
    sample_rate, audio = read(output_path)

    print("Playing audio...")
    sd.play(audio, samplerate=sample_rate)
    sd.wait()
    return output_path
