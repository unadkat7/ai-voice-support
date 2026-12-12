# AI Voice Support

The app records five seconds of mono microphone audio at 16 kHz and saves it to
`input.wav`. `voice_agent/pipeline.py` transcribes it locally with Faster Whisper,
sends the text to Gemini for a short customer-support reply, and uses Gemini TTS
to save that reply as `output.wav` and play it through the speaker.

Copy `.env.example` to `.env` and replace the example value with your Gemini API
key from Google AI Studio. Keep `.env` private; it is ignored by Git.

```powershell
.\.python\python.exe main.py
```

The LLM receives the transcript as the user message and the customer-support
instructions in `voice_agent/llm.py` as its system instruction. Gemini Flash-Lite
TTS uses the same API key. To test speech synthesis by itself:

```powershell
.\.python\python.exe -m voice_agent.tts "Hello! How can I help you today?"
```

To transcribe an existing `input.wav` without recording again:

```powershell
.\.python\python.exe -m voice_agent.stt
```

The first transcription downloads the model into `.models`. Later runs use the
local copy.

The project includes a local Python runtime in `.python` with the packages from
`requirements.txt` installed. If you prefer your own Python installation, install
the packages with `python -m pip install -r requirements.txt` and run `python main.py`.

## Phase 2, Step 1: continuous microphone frames

`voice_agent/streaming_audio.py` captures 16 kHz mono, signed 16-bit PCM in
20 ms frames (320 samples or 640 bytes each). Its microphone callback runs on
PortAudio's thread and hands frames to a bounded `asyncio.Queue` on the event
loop. If processing falls behind, the oldest frame is dropped to avoid building
up audio latency. This step captures frames only; VAD and turn detection come later.

Test it independently for five seconds:

```powershell
.\.python\python.exe experiments\step1_audio_frames.py --seconds 5
```

The script prints frame counts, audio level, dropped frames, and input overflows.

## Phase 2, Step 2: voice activity detection

`voice_agent/vad.py` feeds the 20 ms PCM frames into Silero's 32 ms ONNX windows.
It normalizes 16-bit samples to float32, preserves the model's 64-sample audio
context and recurrent state, and returns a speech probability for each window.
The default threshold is 0.5. This detects speech only; turn endings are a later
step. The local model and its provenance are in `voice_agent/models`.

Test it independently by speaking and pausing during this command:

```powershell
.\.python\python.exe experiments\step2_vad.py --seconds 8
```

The experiment prints speech probability, inference time, and capture drops.
