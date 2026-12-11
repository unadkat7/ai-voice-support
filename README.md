# AI Voice Support

The app records five seconds of mono microphone audio at 16 kHz, saves it to
`input.wav`, plays it through the default speaker, transcribes it locally with
Faster Whisper, and sends the text to Gemini for a short customer-support reply.
Gemini TTS saves that reply as `output.wav` and plays it through the speaker.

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
