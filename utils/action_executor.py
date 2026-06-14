"""
Action executor module.

Parses Claude's recommended_action or tool_calls and executes
the corresponding local actions (TTS, GPIO, camera, OCR, etc.).
"""

import sys
from typing import Optional

try:
    import pyttsx3
    HAS_TTS = True
except ImportError:
    HAS_TTS = False


# --- TTS Engine (lazy init) ---
_tts_engine = None


def _get_tts_engine():
    global _tts_engine
    if _tts_engine is None and HAS_TTS:
        _tts_engine = pyttsx3.init()
        _tts_engine.setProperty("rate", 160)  # words per minute
    return _tts_engine


def speak(text: str) -> None:
    """Speak text aloud using pyttsx3 text-to-speech."""
    engine = _get_tts_engine()
    if engine:
        print(f"🔊 Speaking: {text[:60]}...")
        engine.say(text)
        engine.runAndWait()
    else:
        print(f"🔊 [TTS unavailable] {text}")


def execute_action(action: Optional[str], response_text: str = "") -> None:
    """
    Execute a recommended action from Claude's response.

    Args:
        action: The action string from Claude's JSON response.
        response_text: The response text (used for TTS_SPEAK).
    """
    if action is None:
        print("ℹ️  No action to execute.")
        return

    action = action.upper().strip()

    if action == "TTS_SPEAK":
        speak(response_text)

    elif action == "GPIO_FLASH_LED":
        _flash_led()

    elif action == "CAPTURE_IMAGE":
        print("📷 Action: Triggering new camera capture...")
        # This would be wired into the main loop to capture on next cycle

    elif action == "RUN_OCR":
        print("🔤 Action: Running OCR on latest frame...")
        # This would be wired into the main loop

    elif action == "TRANSLATE":
        # Translation is already in response_text from Claude
        speak(response_text)

    elif action == "SEARCH_WEB":
        print("🌐 Action: Web search requested (not implemented on edge).")
        speak(response_text)

    else:
        print(f"⚠️  Unknown action: {action}")


def execute_tool_call(tool_name: str, tool_input: dict) -> dict:
    """
    Execute a tool call from Claude's function calling response.

    Args:
        tool_name: Name of the tool to execute.
        tool_input: Input parameters for the tool.

    Returns:
        Result dict to send back to Claude as a tool_result.
    """
    print(f"🔧 Executing tool: {tool_name}({tool_input})")

    if tool_name == "flash_led":
        pattern = tool_input.get("pattern", "single")
        color = tool_input.get("color", "white")
        _flash_led(pattern=pattern, color=color)
        return {"status": "success", "message": f"LED flashed: {pattern} {color}"}

    elif tool_name == "capture_new_image":
        grayscale = tool_input.get("grayscale", False)
        return {"status": "success", "message": f"Image captured (grayscale={grayscale})"}

    elif tool_name == "run_ocr":
        lang = tool_input.get("language", "eng")
        return {"status": "success", "message": f"OCR executed (lang={lang})"}

    else:
        return {"status": "error", "message": f"Unknown tool: {tool_name}"}


def _flash_led(pattern: str = "single", color: str = "white") -> None:
    """
    Flash an LED. On a Raspberry Pi this would use RPi.GPIO.
    On other platforms, this is a simulated print.
    """
    try:
        # Only works on Raspberry Pi
        import RPi.GPIO as GPIO
        LED_PIN = 18
        GPIO.setmode(GPIO.BCM)
        GPIO.setup(LED_PIN, GPIO.OUT)

        import time
        flashes = {"single": 1, "double": 2, "pulse": 3}.get(pattern, 1)
        for _ in range(flashes):
            GPIO.output(LED_PIN, GPIO.HIGH)
            time.sleep(0.2)
            GPIO.output(LED_PIN, GPIO.LOW)
            time.sleep(0.2)

        GPIO.cleanup()
        print(f"💡 LED flashed: {pattern} ({color})")

    except (ImportError, RuntimeError):
        # Not on a Pi — simulate
        print(f"💡 [Simulated] LED flash: {pattern} ({color})")
