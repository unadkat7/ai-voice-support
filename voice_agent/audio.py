"""Record a short microphone sample and play it back."""

from pathlib import Path

import sounddevice as sd
from scipy.io.wavfile import write


SAMPLE_RATE = 16_000
DURATION = 5


def record_and_play(output_path: str | Path = "input.wav") -> Path:
    """Record five seconds of mono audio, save it, and play it back."""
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

    print("Playing audio...")
    sd.play(audio, samplerate=SAMPLE_RATE)
    sd.wait()
    return output_path
