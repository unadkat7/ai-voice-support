# AI Voice Support

The app records five seconds of mono microphone audio at 16 kHz, saves it to
`input.wav`, plays it through the default speaker, and prints a transcript using
Faster Whisper's `base` model on the CPU.

```powershell
.\.python\python.exe main.py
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
