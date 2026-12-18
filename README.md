# AI Voice Support

## Phase 1

`main.py` runs the original five-second microphone -> Faster Whisper -> Gemini LLM -> Gemini TTS -> speaker pipeline. Copy `.env.example` to `.env`, add a Gemini API key, and run `.\.python\python.exe main.py`.

## Phase 2: continuous voice agent

The independent audio modules remain useful for inspecting each stage:

- `voice_agent/streaming_audio.py`: 16 kHz mono PCM microphone frames, 20 ms each.
- `voice_agent/vad.py`: Silero ONNX speech probabilities, using 32 ms windows.
- `voice_agent/turns.py`: 200 ms before speech, 160 ms to start a turn, 640 ms of silence to end it, and a 30 s cap.
- `voice_agent/turn_runner.py` and `voice_agent/live_turns.py`: process completed turns in cancellable asyncio tasks.

The LiveKit agent uses room audio and LiveKit's own turn handling for the WebRTC session. It uses Gemini speech recognition, Gemini streaming LLM, local quantized Kokoro TTS, and Silero VAD. It keeps the last 12 chat items in each room session. Speaking while it responds interrupts playback. Providers are constructed separately in `build_session` in `voice_agent/livekit_agent.py` and can be swapped for other LiveKit-compatible adapters.

## Run locally

Install dependencies with `.\.python\python.exe -m pip install -r requirements.txt`. Add `GEMINI_API_KEY` to `.env`. Set `GEMINI_STT_MODEL` to choose a separate transcription model. Place the [Kokoro ONNX release model files](https://github.com/thewh1teagle/kokoro-onnx/releases/tag/model-files-v1.1) at `.models/kokoro/kokoro-v1.0.int8.onnx` and `.models/kokoro/voices-v1.0.bin`.

Start the official LiveKit server in one PowerShell terminal:

```powershell
.\.tools\livekit\livekit-server.exe --dev
```

In a second terminal, start the agent:

```powershell
.\.python\python.exe -m voice_agent.livekit_agent dev
```

In a third terminal, create a room and serve the minimal browser client:

```powershell
.\.python\python.exe setup_room.py
.\.python\python.exe -m http.server 8000 --directory browser_test
```

Open `http://127.0.0.1:8000`, paste the printed token, and connect. The browser publishes microphone audio and plays the agent's response. The first agent join can take a few seconds while local models load.

The server's `devkey` / `secret` credentials and printed browser token are for local testing only. Gemini API usage is subject to Google free-tier quotas. Transcription runs after each speech turn and does not produce partial words while you speak. No RAG, tools, database, or dashboard is included.

## Manual Phase 2 check

Use headphones to prevent the speaker from feeding back into the microphone. Keep the server, agent, and browser server terminals open. In the browser, click **Connect and publish microphone** once and allow microphone access.

1. Confirm the page says **microphone published** and **Other participants: 1**. The agent terminal should say `registered worker` and then `received job request`.
2. Ask, “What can you help me with?” The transcript list should show your words, followed by the agent's reply. **Agent audio: subscribed** should appear and you should hear the reply.
3. Ask a second question without clicking Connect again. This checks continuous capture and repeated turns.
4. Say, “I have a question about an order,” pause briefly in the middle, then finish. Check that the transcript remains one sensible utterance. After a longer pause, the agent should respond.
5. While the agent is speaking, start another question. Its speech should stop and it should answer the new question. Try speaking clearly for more than a quarter second.
6. Ask, “My name is Sam.” Then ask, “What name did I just tell you?” The agent should answer Sam within the same room session. Disconnecting starts a new session.

If **Other participants** stays at 0, check the server and agent terminals. If the transcript never shows your words, check browser microphone permission and Gemini errors in the agent terminal. If the transcript appears but you hear no reply, click **Enable agent audio** if it appears, then check device volume and Kokoro errors. The agent's first response can be slower while local speech components initialize. Performance measurement was deliberately left out of this phase.
