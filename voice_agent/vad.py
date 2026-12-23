"""Path to the Silero model used by LiveKit's VAD plugin."""

from pathlib import Path


MODEL_PATH = Path(__file__).resolve().parent / "models" / "silero_vad.onnx"
