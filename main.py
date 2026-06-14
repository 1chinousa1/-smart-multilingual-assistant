"""
Smart Multilingual Assistant — Main Entry Point

Orchestrates the full edge-to-cloud pipeline:
1. Listen for voice input (VAD-triggered recording)
2. Transcribe speech to text (Whisper)
3. Optionally capture a camera frame
4. Send text + image to Claude for reasoning
5. Parse structured response and execute actions

Usage:
    python main.py              # Full interactive loop
    python main.py --text-only  # Text input mode (no mic/camera hardware needed)
    python main.py --demo       # Run a demo with sample text + image
"""

import argparse
import json
import os
import sys

from dotenv import load_dotenv

# Load .env file if present
load_dotenv()

from cloud.claude_client import query_claude, query_claude_simple
from utils.action_executor import execute_action, execute_tool_call
from utils.image_utils import image_file_to_base64


def run_interactive_loop():
    """
    Full hardware loop: mic → transcribe → (optional camera) → Claude → action.
    Requires a microphone and optionally a camera.
    """
    from edge.audio_capture import record_until_silence
    from edge.transcriber import transcribe
    from edge.camera_capture import capture_frame, preprocess_frame, frame_to_base64

    whisper_mode = os.environ.get("WHISPER_MODE", "local")
    camera_index = int(os.environ.get("CAMERA_INDEX", "0"))

    print("=" * 60)
    print("  🧠 Smart Multilingual Assistant")
    print("  Say 'quit' or 'exit' to stop.")
    print("=" * 60)

    while True:
        try:
            # Step 1: Listen and record
            wav_bytes = record_until_silence()

            # Step 2: Transcribe
            text = transcribe(wav_bytes, mode=whisper_mode)

            if not text.strip():
                print("⚠️  Empty transcription, listening again...")
                continue

            # Check for quit commands
            if text.strip().lower() in ("quit", "exit", "stop", "bye"):
                print("👋 Goodbye!")
                break

            print(f"\n📝 You said: {text}")

            # Step 3: Check if user wants visual analysis
            visual_keywords = ["see", "look", "read", "what does", "show", "image", "photo", "camera"]
            include_image = any(kw in text.lower() for kw in visual_keywords)

            image_b64 = None
            if include_image:
                try:
                    frame = capture_frame(camera_index)
                    jpeg_bytes = preprocess_frame(frame)
                    image_b64 = frame_to_base64(jpeg_bytes)
                except Exception as e:
                    print(f"⚠️  Camera error: {e} — proceeding without image.")

            # Step 4: Query Claude
            result = query_claude(text, image_base64=image_b64)

            # Step 5: Display and execute
            _display_result(result)
            execute_action(result.get("recommended_action"), result.get("response_text", ""))

            # Handle any tool calls
            for tool_call in result.get("tool_calls", []):
                tool_result = execute_tool_call(tool_call["tool_name"], tool_call["tool_input"])
                print(f"  🔧 Tool result: {tool_result}")

            print()

        except KeyboardInterrupt:
            print("\n👋 Interrupted. Goodbye!")
            break


def run_text_mode():
    """
    Text-only mode: type input instead of speaking.
    No hardware required — good for testing the Claude integration.
    """
    print("=" * 60)
    print("  🧠 Smart Multilingual Assistant (Text Mode)")
    print("  Type your message. 'quit' to exit.")
    print("  Prefix with 'image:path/to/file.jpg' to include an image.")
    print("=" * 60)

    while True:
        try:
            user_input = input("\n💬 You: ").strip()
            if not user_input:
                continue
            if user_input.lower() in ("quit", "exit"):
                print("👋 Goodbye!")
                break

            # Check for image prefix
            image_b64 = None
            text = user_input
            if user_input.startswith("image:"):
                parts = user_input.split(" ", 1)
                image_path = parts[0].replace("image:", "")
                text = parts[1] if len(parts) > 1 else "What do you see in this image?"
                try:
                    image_b64 = image_file_to_base64(image_path)
                except FileNotFoundError as e:
                    print(f"⚠️  {e}")
                    continue

            result = query_claude(text, image_base64=image_b64)
            _display_result(result)
            execute_action(result.get("recommended_action"), result.get("response_text", ""))

        except KeyboardInterrupt:
            print("\n👋 Goodbye!")
            break


def run_demo():
    """
    Demo mode: sends a sample query to Claude to verify the integration works.
    """
    print("=" * 60)
    print("  🧠 Smart Multilingual Assistant — Demo")
    print("=" * 60)

    # Demo 1: Text-only query
    print("\n--- Demo 1: Text-only query ---")
    result = query_claude("Hello, what languages can you understand?")
    _display_result(result)

    # Demo 2: Check if a sample image exists
    print("\n--- Demo 2: Image + text query ---")
    sample_images = ["sample.jpg", "tests/sample_image.jpg", "test_capture_raw.jpg"]
    image_b64 = None
    for img_path in sample_images:
        if os.path.exists(img_path):
            image_b64 = image_file_to_base64(img_path)
            break

    if image_b64:
        result = query_claude("What do you see in this image?", image_base64=image_b64)
    else:
        result = query_claude("Describe what a smart assistant camera might see on a desk.")
        print("  (No sample image found — sent text-only)")

    _display_result(result)
    print("\n🎉 Demo complete!")


def _display_result(result: dict) -> None:
    """Pretty-print Claude's structured response."""
    print("\n" + "─" * 50)
    print(f"  🧠 Thought: {result.get('thought_process', 'N/A')}")
    print(f"  💬 Response: {result.get('response_text', 'N/A')}")
    print(f"  🎯 Action: {result.get('recommended_action', 'None')}")
    print(f"  🌐 Language: {result.get('language_detected', '?')}")
    print(f"  📊 Confidence: {result.get('confidence', 0):.0%}")

    if result.get("tool_calls"):
        print(f"  🔧 Tool calls: {len(result['tool_calls'])}")
        for tc in result["tool_calls"]:
            print(f"     → {tc['tool_name']}({json.dumps(tc['tool_input'])})")

    print("─" * 50)


def main():
    parser = argparse.ArgumentParser(description="Smart Multilingual Assistant")
    parser.add_argument(
        "--text-only",
        action="store_true",
        help="Text input mode (no microphone/camera needed)",
    )
    parser.add_argument(
        "--demo",
        action="store_true",
        help="Run a demo query to verify Claude integration",
    )
    args = parser.parse_args()

    # Verify API key is set
    if not os.environ.get("ANTHROPIC_API_KEY"):
        print("❌ ANTHROPIC_API_KEY not set!")
        print("   export ANTHROPIC_API_KEY='your-key-here'")
        print("   Or create a .env file from .env.example")
        sys.exit(1)

    if args.demo:
        run_demo()
    elif args.text_only:
        run_text_mode()
    else:
        run_interactive_loop()


if __name__ == "__main__":
    main()
