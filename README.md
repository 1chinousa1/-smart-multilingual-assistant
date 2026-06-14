# 🧠 Smart Multilingual Assistant

An edge-to-cloud AI assistant that combines local hardware sensors (camera + microphone) with Claude's reasoning capabilities. Captures real-world audio and visual data on the edge, processes it locally, and sends structured payloads to Claude for intelligent multi-modal responses.

## Architecture

```
┌──────────────────────────────────────────────────┐
│                   EDGE DEVICE                     │
│                                                   │
│  🎤 Microphone ──► VAD ──► Whisper (STT)         │
│  📷 Camera ──► OpenCV ──► Preprocessing ──► OCR  │
│                                                   │
│         ┌─────────────────────┐                   │
│         │  Payload Builder    │                   │
│         │  (text + image b64) │                   │
│         └────────┬────────────┘                   │
└──────────────────┼───────────────────────────────┘
                   │ HTTPS
                   ▼
┌──────────────────────────────────────────────────┐
│               ANTHROPIC CLAUDE API                │
│                                                   │
│  System Prompt ──► Structured JSON Reasoning      │
│  Tool Calling  ──► Action Commands                │
│                                                   │
│  Response: {thought_process, response_text,       │
│             recommended_action}                   │
└──────────────────────────────────────────────────┘
                   │
                   ▼
┌──────────────────────────────────────────────────┐
│             LOCAL ACTION EXECUTOR                 │
│                                                   │
│  TTS Feedback · GPIO Control · Display Output     │
└──────────────────────────────────────────────────┘
```

## Features

- **Voice Activity Detection** — auto-triggers recording on speech, stops on silence
- **Speech-to-Text** — local Whisper transcription (OpenAI API or Faster-Whisper)
- **Computer Vision** — camera snapshots with OCR (Tesseract) or object detection (YOLOv8)
- **Claude Integration** — structured multi-modal API calls with vision + text payloads
- **Multi-Agent Prompt Framework** — Claude returns structured JSON with reasoning, response, and action commands
- **Tool Calling** — Claude can trigger local actions (GPIO, TTS, LED control)

## Quick Start

```bash
# Clone
git clone https://github.com/1chinousa1/smart-multilingual-assistant.git
cd smart-multilingual-assistant

# Virtual environment
python3 -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Set API key
export ANTHROPIC_API_KEY="your-key-here"

# Test hardware
python tests/test_cam.py
python tests/test_mic.py

# Run the assistant
python main.py
```

## Project Structure

```
smart-multilingual-assistant/
├── main.py                  # Entry point — orchestrates the full pipeline
├── requirements.txt
├── .env.example
├── .gitignore
├── edge/
│   ├── __init__.py
│   ├── audio_capture.py     # VAD + microphone recording
│   ├── camera_capture.py    # OpenCV frame capture + preprocessing
│   └── transcriber.py       # Whisper STT integration
├── cloud/
│   ├── __init__.py
│   ├── claude_client.py     # Anthropic SDK payload builder + API calls
│   └── prompts.py           # System prompts + structured output schemas
├── utils/
│   ├── __init__.py
│   ├── image_utils.py       # Base64 encoding, cropping, compression
│   └── action_executor.py   # Parse + execute Claude's action commands
└── tests/
    ├── test_cam.py           # Hardware verification — camera
    └── test_mic.py           # Hardware verification — microphone
```

## Configuration

Copy `.env.example` to `.env` and fill in your API key:

```bash
cp .env.example .env
```

| Variable | Description |
|----------|-------------|
| `ANTHROPIC_API_KEY` | Your Anthropic API key |
| `WHISPER_MODE` | `api` (OpenAI API) or `local` (Faster-Whisper) |
| `CAMERA_INDEX` | Camera device index (default: `0`) |
| `CLAUDE_MODEL` | Model to use (default: `claude-sonnet-4-20250514`) |

## Tech Stack

- **Python 3.10+**
- **OpenCV** — camera capture and image processing
- **PyAudio / SoundDevice** — microphone input
- **Whisper** — speech-to-text (local or API)
- **Tesseract OCR** — optical character recognition
- **Anthropic SDK** — Claude API integration
- **pyttsx3** — text-to-speech feedback

## License

MIT
# -smart-multilingual-assistant
