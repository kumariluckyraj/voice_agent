import sounddevice as sd
import numpy as np
from scipy.io.wavfile import write as wav_write
from faster_whisper import WhisperModel
import tempfile, os

SAMPLE_RATE = 16000
SILENCE_THRESHOLD = 0.01   
SILENCE_DURATION = 1.5     
CHUNK_DURATION = 0.1      


model = WhisperModel("base", device="cpu", compute_type="int8")

def record_until_silence() -> np.ndarray:
    """Record from mic until user stops speaking. Returns audio array."""
    print("\n🎙  Listening... (speak now, pause to submit)")
    chunks = []
    silent_chunks = 0
    max_silent_chunks = int(SILENCE_DURATION / CHUNK_DURATION)
    speaking_started = False

    with sd.InputStream(samplerate=SAMPLE_RATE, channels=1, dtype='float32') as stream:
        while True:
            chunk, _ = stream.read(int(SAMPLE_RATE * CHUNK_DURATION))
            rms = np.sqrt(np.mean(chunk**2))

            if rms > SILENCE_THRESHOLD:
                speaking_started = True
                silent_chunks = 0
                chunks.append(chunk)
            elif speaking_started:
                chunks.append(chunk)
                silent_chunks += 1
                if silent_chunks >= max_silent_chunks:
                    break

    return np.concatenate(chunks, axis=0).flatten()

def transcribe(audio: np.ndarray) -> str:
    """Run Whisper on audio array, return transcribed text."""
    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
        wav_write(f.name, SAMPLE_RATE, (audio * 32767).astype(np.int16))
        tmp_path = f.name

    segments, _ = model.transcribe(tmp_path, language="en")
    os.unlink(tmp_path)
    return " ".join(seg.text.strip() for seg in segments).strip()

def listen_and_transcribe() -> str:
    """Full pipeline: record → transcribe → return text."""
    audio = record_until_silence()
    print(" Transcribing...")
    text = transcribe(audio)
    print(f" You said: {text}")
    return text