"""
Hardware test: Microphone recording.

Records 5 seconds of audio from the default microphone and saves a .wav file.
Run this to verify your microphone is working before using the full assistant.

Usage:
    python tests/test_mic.py
"""

import sys
import os

# Add project root to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from edge.audio_capture import record_fixed


def main():
    print("=" * 50)
    print("  Microphone Hardware Test")
    print("=" * 50)

    try:
        # Record 5 seconds of audio
        wav_bytes = record_fixed(seconds=5.0)

        # Save to disk
        output_path = "test_recording.wav"
        with open(output_path, "wb") as f:
            f.write(wav_bytes)

        print(f"  ✅ Saved: {output_path} ({len(wav_bytes)} bytes)")
        print(f"  ✅ Duration: ~5.0s at 16kHz mono")
        print("\n🎉 Microphone test PASSED!")
        print(f"   Play it back: aplay {output_path}  (Linux)")
        print(f"                 afplay {output_path} (macOS)")

    except ImportError as e:
        print(f"\n❌ Missing dependency: {e}")
        print("   Run: pip install sounddevice")
        sys.exit(1)

    except Exception as e:
        print(f"\n❌ Microphone error: {e}")
        print("   Check that a microphone is connected and permissions are granted.")
        sys.exit(1)


if __name__ == "__main__":
    main()
