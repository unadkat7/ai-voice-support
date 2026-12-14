# AI Voice Support

## Phase 1

`main.py` runs the original five-second microphone → Faster Whisper → Gemini
LLM → Gemini TTS → speaker pipeline. Copy `.env.example` to `.env`, add a
Gemini API key, and run `.\.python\python.exe main.py`.

## Phase 2: continuous voice groundwork

- `voice_agent/streaming_audio.py`: 16 kHz mono PCM microphone frames, 20 ms each.
- `voice_agent/vad.py`: Silero ONNX speech probabilities, using 32 ms windows.
- `voice_agent/turns.py`: keeps 200 ms of audio before speech, starts after 160 ms
  of detected speech, and ends after 640 ms of silence. A turn is capped at 30 s.
- `voice_agent/turn_runner.py` and `voice_agent/live_turns.py`: capture and process
  completed turns in separate asyncio tasks. New completed turns cancel the old
  task. A coroutine can cancel promptly; blocking work will need an async provider
  adapter or process-level cancellation in later steps.

These modules do not yet connect to STT, LLM, TTS, or a LiveKit agent. They can
be tested independently with synthetic frames and an async processing callback.

## Self-hosted LiveKit room

The project uses the official LiveKit 1.14.0 Windows server binary under
`.tools/livekit` and `livekit-api==2.0.1` for room creation and tokens. Start
the server in one PowerShell terminal:

```powershell
.\.tools\livekit\livekit-server.exe --dev
```

In another terminal, create a room and obtain a local browser token:

```powershell
.\.python\python.exe setup_room.py
.\.python\python.exe -m http.server 8000 --directory browser_test
```

Open `http://127.0.0.1:8000`, paste the printed token, and connect. The minimal
browser page publishes microphone audio into the room. There is no agent in the
room yet; that is Phase 2 Step 6. Development mode uses `devkey` / `secret`
locally and is unsuitable for an exposed server.
