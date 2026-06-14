"""
Audio capture module with Voice Activity Detection (VAD).

Uses webrtcvad for silence detection and sounddevice for microphone input.
Recording starts when speech is detected and stops after sustained silence.
"""

import io
import wave
import collections
import numpy as np

try:
    import sounddevice as sd
except ImportError:
    sd = None

try:
    import webrtcvad
except ImportError:
    webrtcvad = None


# --- Configuration ---
SAMPLE_RATE = 16000        # 16kHz required by webrtcvad
FRAME_DURATION_MS = 30     # 10, 20, or 30ms frames for webrtcvad
CHANNELS = 1
DTYPE = "int16"

# VAD tuning
VAD_AGGRESSIVENESS = 2           # 0 (least aggressive) to 3 (most aggressive)
SPEECH_FRAMES_THRESHOLD = 10     # consecutive voiced frames to start recording
SILENCE_FRAMES_THRESHOLD = 30    # consecutive silent frames to stop recording


def _frame_generator(audio_data: np.ndarray, frame_size: int):
    """Yield fixed-size frames from a numpy audio buffer."""
    offset = 0
    while offset + frame_size <= len(audio_data):
        yield audio_data[offset : offset + frame_size].tobytes()
        offset += frame_size


def record_until_silence(
    max_seconds: float = 15.0,
    sample_rate: int = SAMPLE_RATE,
    vad_aggressiveness: int = VAD_AGGRESSIVENESS,
) -> bytes:
    """
    Record audio from the default microphone, starting on speech detection
    and stopping after sustained silence.

    Returns:
        Raw WAV file bytes.
    """
    if sd is None:
        raise ImportError("sounddevice is required: pip install sounddevice")
    if webrtcvad is None:
        raise ImportError("webrtcvad is required: pip install webrtcvad")

    vad = webrtcvad.Vad(vad_aggressiveness)
    frame_size = int(sample_rate * FRAME_DURATION_MS / 1000)  # samples per frame

    print("🎤 Listening... speak now.")

    # Record a fixed buffer, then apply VAD to trim
    raw = sd.rec(
        int(max_seconds * sample_rate),
        samplerate=sample_rate,
        channels=CHANNELS,
        dtype=DTYPE,
    )
    sd.wait()

    # Flatten to 1D
    audio = raw.flatten()

    # Run VAD to find speech boundaries
    speech_start = None
    speech_end = None
    ring_buffer = collections.deque(maxlen=SILENCE_FRAMES_THRESHOLD)
    triggered = False

    for i, frame_bytes in enumerate(_frame_generator(audio, frame_size)):
        is_speech = vad.is_speech(frame_bytes, sample_rate)

        if not triggered:
            ring_buffer.append(is_speech)
            num_voiced = sum(ring_buffer)
            if num_voiced > SPEECH_FRAMES_THRESHOLD * 0.8:
                triggered = True
                speech_start = max(0, (i - len(ring_buffer)) * frame_size)
                ring_buffer.clear()
        else:
            ring_buffer.append(is_speech)
            num_silent = len(ring_buffer) - sum(ring_buffer)
            if num_silent > SILENCE_FRAMES_THRESHOLD * 0.9:
                speech_end = (i + 1) * frame_size
                break

    if speech_start is None:
        print("⚠️  No speech detected.")
        speech_start = 0
        speech_end = len(audio)

    if speech_end is None:
        speech_end = len(audio)

    trimmed = audio[speech_start:speech_end]
    print(f"✅ Captured {len(trimmed) / sample_rate:.1f}s of audio.")

    # Encode as WAV bytes
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(CHANNELS)
        wf.setsampwidth(2)  # int16 = 2 bytes
        wf.setframerate(sample_rate)
        wf.writeframes(trimmed.tobytes())

    return buf.getvalue()


def record_fixed(seconds: float = 5.0, sample_rate: int = SAMPLE_RATE) -> bytes:
    """Simple fixed-duration recording (no VAD). Good for testing."""
    if sd is None:
        raise ImportError("sounddevice is required: pip install sounddevice")

    print(f"🎤 Recording {seconds}s...")
    raw = sd.rec(
        int(seconds * sample_rate),
        samplerate=sample_rate,
        channels=CHANNELS,
        dtype=DTYPE,
    )
    sd.wait()
    print("✅ Done.")

    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(CHANNELS)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(raw.tobytes())

    return buf.getvalue()
