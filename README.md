# voice-claude

Hands-free voice input for AI coding agents. Speak your prompts — voice-claude transcribes them in real time and forwards them to your agent of choice (Claude Code CLI or Gemini).

---

## Features

- **Press-to-speak** mode: press ENTER to record, auto-submits after a pause
- **Fully hands-free** (`--auto`) mode: continuous VAD (Voice Activity Detection), no key press needed
- Local, offline transcription via [faster-whisper](https://github.com/SYSTRAN/faster-whisper) (Whisper `base` model)
- Pluggable agent bridge: ships with a Gemini bridge (`agent_bridge.py`), easily swappable for Claude Code CLI

---

## Project Structure

```
voice-claude/
├── main.py            # Entry point — CLI arg parsing, manual/auto loops
├── voice_input.py     # Microphone recording + Whisper transcription
├── agent_bridge.py    # Agent backend (Gemini API bridge)
├── install.sh         # One-shot setup script
├── requirements.txt   # Python dependencies
├── README.md
├── REPORT.md
└── LICENSE
```

---

## Dependencies

| Package | Purpose |
|---|---|
| `faster-whisper` | Local speech-to-text (CTranslate2-backed Whisper) |
| `sounddevice` | Cross-platform microphone capture |
| `numpy` | Audio buffer manipulation |
| `scipy` | WAV file writing |

All Python dependencies are listed in `requirements.txt`.

**System requirements:**
- Python 3.9+
- `portaudio` (required by `sounddevice`) — see platform notes below
- Node.js + npm (only if using the Claude Code CLI bridge)

---

## Installation

### 1. Clone the repo

```bash
git clone https://github.com/name/abc.git
cd Voice
```

### 2. Install system audio library

**macOS:**
```bash
brew install portaudio
```

**Ubuntu / Debian:**
```bash
sudo apt-get install portaudio19-dev python3-dev
```

**Windows:**
PortAudio is bundled with the `sounddevice` wheel on Windows — no extra step needed.

### 3. Run the setup script

```bash
bash install.sh
```

This will:
- Verify your Python version
- Install all Python packages from `requirements.txt`
- Download the Whisper `base` model (~145 MB, first run only, cached to `~/.cache/huggingface/`)
- Check whether the `claude` CLI is installed (optional — only needed for the Claude Code bridge)

### 4. (Optional) Install Claude Code CLI

If you want to route transcribed speech to Claude Code instead of Gemini:

```bash
npm install -g @anthropic-ai/claude-code
claude --auth
```

### 5. Set your API key

The Gemini bridge reads its key from the top of `agent_bridge.py`. Replace the placeholder value:

```python
GEMINI_API_KEY = "YOUR_KEY_HERE"
```

Or export it as an environment variable and update `agent_bridge.py` to read from `os.environ`.

---

## Running

### Press-to-speak mode (default)

```bash
python3 main.py
```

Press **ENTER** to start recording. Speak, then pause — the transcript is sent automatically.  
Type directly at the prompt to skip voice input for that turn.  
Type `exit` or `quit` to end the session.

### Fully hands-free mode

```bash
python3 main.py --auto
```

The microphone is always listening. Speech is detected automatically; a 1.5-second pause triggers transcription and submission.  
Say **"exit now"**, **"quit agent"**, or **"stop agent"** to end the session. Press **Ctrl+C** at any time.

---

## Configuration

Tunable constants in `voice_input.py`:

| Constant | Default | Description |
|---|---|---|
| `SAMPLE_RATE` | `16000` | Audio sample rate (Hz) — Whisper expects 16 kHz |
| `SILENCE_THRESHOLD` | `0.01` | RMS amplitude below which audio is considered silence |
| `SILENCE_DURATION` | `1.5` | Seconds of silence before recording stops |
| `CHUNK_DURATION` | `0.1` | Audio polling interval (seconds) |

Increase `SILENCE_THRESHOLD` in noisy environments. Decrease `SILENCE_DURATION` for snappier responses.

---

## Data & Model Placement

- The Whisper model is downloaded automatically on first run by `faster-whisper` and cached at:
  - **Linux/macOS:** `~/.cache/huggingface/hub/`
  - **Windows:** `%USERPROFILE%\.cache\huggingface\hub\`
- No other external data files are required.
- No audio is stored permanently — recordings are written to a system temp file, transcribed, and immediately deleted.

---

## License

MIT — see [LICENSE](LICENSE).