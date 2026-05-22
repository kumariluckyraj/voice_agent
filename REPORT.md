# REPORT — voice-claude: Design Decisions & Trade-offs

## Motivation

The modern AI coding agent workflow has a subtle friction point: the keyboard. Dictating intent is often faster than typing it, especially for longer, exploratory prompts ("refactor this module so that…", "add error handling everywhere the API is called…"). The goal of this project was to create a lightweight, local-first voice layer that could sit in front of an existing agent CLI without modifying the agent itself.

Claude Code was the natural primary target — it is a terminal-first coding agent with a clean text interface, which makes it straightforward to drive programmatically. Gemini was added as a secondary backend to demonstrate that the voice layer is agent-agnostic.

---

## Choice of Speech-to-Text Engine

The central technical decision was which STT engine to use.

**The shortlist:**

| Option | Accuracy | Latency | Privacy | Cost |
|---|---|---|---|---|
| OpenAI Whisper API | High | Low (cloud) | Data leaves device | Per-request cost |
| Google Speech-to-Text | High | Low (cloud) | Data leaves device | Per-request cost |
| faster-whisper (local) | High | Medium (CPU) | Fully local | Free |
| SpeechRecognition + Google (free tier) | Medium | Low | Data leaves device | Free but rate-limited |
| Vosk | Medium | Low (local) | Fully local | Free |

**Why faster-whisper:**

The overriding concern for a developer tool is privacy — source code, architecture discussions, and internal project names should not be transmitted to a third-party cloud service on every prompt. This ruled out the cloud APIs immediately.

Among local options, Whisper (originally from OpenAI, used here via the `faster-whisper` reimplementation backed by CTranslate2) offers substantially better accuracy than Vosk, particularly on technical vocabulary — function names, framework names, and code-specific terms that a developer is likely to dictate. The `base` model strikes the right balance: it runs comfortably in real time on a laptop CPU with `int8` quantization, and its accuracy on English technical speech is good enough for practical use.

`faster-whisper` specifically was chosen over the original `openai-whisper` package because it is significantly faster at inference (3–4× on CPU) due to CTranslate2 optimisation, and it has a smaller memory footprint.

**The trade-off accepted:** The `base` model makes occasional errors on uncommon proper nouns and highly domain-specific terms. The `small` or `medium` models would reduce this at the cost of higher latency. The constants at the top of `voice_input.py` are deliberately exposed so users can swap to a larger model with a one-line change.

---

## Integration Method

**How voice connects to the agent:**

The design keeps the voice layer and the agent layer strictly separated. `voice_input.py` knows nothing about agents — it returns a plain Python string. `agent_bridge.py` knows nothing about audio — it receives a plain string. `main.py` is the thin glue between them.

This separation was deliberate. It means the STT engine can be swapped without touching the bridge, and a different agent (Claude Code, GPT-4, a local Ollama model) can be plugged in by replacing only `agent_bridge.py`.

**Why not pipe into the Claude Code CLI process directly?**

The most direct integration would be to spawn `claude` as a subprocess and write transcribed text to its stdin. This was evaluated and rejected for two reasons:

1. Claude Code's interactive terminal UI (built on ink/React) does not behave predictably when its stdin is piped from a parent process — readline handling, prompt rendering, and signal propagation all become fragile.
2. Claude Code exposes no stable programmatic API surface at the subprocess level. Any integration relying on parsing its stdout would break across versions.

The chosen approach — using Claude Code's `/api` mode or treating it as a command runner — is more stable. The current `agent_bridge.py` ships with a Gemini HTTP backend as a working demonstration; wiring it to Claude Code's SDK or API endpoint is a straight substitution.

**Conversation history:**

`AgentBridge` maintains a `self.history` list and sends the full conversation on every turn. This is the standard pattern for stateless HTTP LLM APIs and ensures multi-turn coherence (the agent can refer back to earlier instructions). The trade-off is that very long sessions accumulate tokens; a production version would implement a sliding window or summarisation step.

---

## VAD (Voice Activity Detection) Design

Recording stops when a configurable period of silence is detected, measured by the RMS amplitude of each audio chunk. This is a simple energy-based VAD rather than a model-based one (e.g. Silero VAD, WebRTC VAD).

**Why energy-based VAD:**

- Zero additional dependencies
- Sufficient for a quiet or semi-quiet developer environment
- Instantaneous — no model inference overhead

**The trade-off:** Energy-based detection is fooled by consistent background noise (fans, open-plan offices, music). A model-based VAD like [Silero VAD](https://github.com/snakers4/silero-vad) would be more robust in noisy environments. This is the most obvious upgrade path for the project.

The `SILENCE_THRESHOLD` and `SILENCE_DURATION` constants are surfaced at the top of `voice_input.py` precisely so users can tune them for their environment without reading the implementation.

---

## Two Interaction Modes

**Manual (press-to-speak):** The user presses ENTER before speaking. This mirrors the familiar push-to-talk pattern and eliminates accidental submissions from background speech. It also lets the user type a message directly, bypassing voice entirely — useful when in a noisy environment or when precision matters.

**Auto (--auto):** The microphone is always open; the VAD loop runs continuously. This is the truly hands-free experience but requires a quiet environment. Offering both modes rather than committing to one was a deliberate product decision: auto mode is powerful, but a developer in a coffee shop needs the manual fallback.

---

## Limitations & Known Trade-offs

**Latency:** On a mid-range CPU, the `base` Whisper model introduces roughly 1–3 seconds of transcription latency for a 5–10 second utterance. This is perceptible but acceptable for the use case (you are waiting for an LLM to respond anyway). The latency is dominated by model inference, not I/O.

**Language:** The transcription pipeline is hard-coded to `language="en"` in `voice_input.py`. Removing that parameter would enable Whisper's automatic language detection, at the cost of a small additional latency.

**Single microphone source:** `sounddevice` uses the system default input device. There is no device-selection UI. Users with multiple audio inputs (e.g. a headset and a built-in mic) must set their OS default before running.

**No streaming transcription:** Audio is recorded in full, then transcribed. A streaming approach (transcribing chunks as they arrive, stitching results) would feel more responsive but is significantly more complex and was out of scope for this version.

**API key handling:** The Gemini API key is currently stored as a string literal in `agent_bridge.py`. This is fine for local personal use but should be moved to an environment variable or secrets manager before sharing or deploying.

---

## Dependency Licence Review

The key runtime dependencies and their licences are:

| Package | Licence |
|---|---|
| `faster-whisper` | MIT |
| `sounddevice` | MIT |
| `numpy` | BSD 3-Clause |
| `scipy` | BSD 3-Clause |
| `CTranslate2` (transitive, via faster-whisper) | MIT |

All dependencies are permissively licensed (MIT or BSD). The project is therefore released under the **MIT licence**, which is compatible with all of the above.