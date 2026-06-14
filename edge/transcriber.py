"""
Speech-to-text transcription using Whisper.

Supports two modes:
- "local": Faster-Whisper running on-device (no API key needed)
- "api": OpenAI Whisper API (requires OPENAI_API_KEY)
"""

import io
import os
import tempfile
from pathlib import Path


def transcribe_local(wav_bytes: bytes, model_size: str = "base") -> str:
    """
    Transcribe audio using Faster-Whisper running locally.

    Args:
        wav_bytes: WAV file bytes.
        model_size: Whisper model size — "tiny", "base", "small", "medium", "large-v3".

    Returns:
        Transcribed text string.
    """
    try:
        from faster_whisper import WhisperModel
    except ImportError:
        raise ImportError("faster-whisper is required: pip install faster-whisper")

    # Write WAV bytes to a temp file (faster-whisper needs a file path)
    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
        tmp.write(wav_bytes)
        tmp_path = tmp.name

    try:
        model = WhisperModel(model_size, device="cpu", compute_type="int8")
        segments, info = model.transcribe(tmp_path, beam_size=5)

        text_parts = []
        for segment in segments:
            text_parts.append(segment.text.strip())

        transcript = " ".join(text_parts)
        print(f"🗣️  Transcribed ({info.language}, {info.language_probability:.0%}): {transcript[:80]}")
        return transcript

    finally:
        os.unlink(tmp_path)


def transcribe_api(wav_bytes: bytes) -> str:
    """
    Transcribe audio using the OpenAI Whisper API.

    Requires OPENAI_API_KEY environment variable.

    Args:
        wav_bytes: WAV file bytes.

    Returns:
        Transcribed text string.
    """
    try:
        from openai import OpenAI
    except ImportError:
        raise ImportError("openai is required: pip install openai")

    api_key = os.environ.get("OPENAI_API_KEY")
    if not api_key:
        raise ValueError("OPENAI_API_KEY environment variable not set")

    client = OpenAI(api_key=api_key)

    # Wrap bytes in a file-like object with a name attribute
    audio_file = io.BytesIO(wav_bytes)
    audio_file.name = "recording.wav"

    response = client.audio.transcriptions.create(
        model="whisper-1",
        file=audio_file,
    )

    transcript = response.text.strip()
    print(f"🗣️  Transcribed (API): {transcript[:80]}")
    return transcript


def transcribe(wav_bytes: bytes, mode: str = "local") -> str:
    """
    Unified transcription entry point.

    Args:
        wav_bytes: WAV file bytes.
        mode: "local" for Faster-Whisper, "api" for OpenAI API.

    Returns:
        Transcribed text string.
    """
    if mode == "local":
        return transcribe_local(wav_bytes)
    elif mode == "api":
        return transcribe_api(wav_bytes)
    else:
        raise ValueError(f"Unknown transcription mode: {mode!r}. Use 'local' or 'api'.")
