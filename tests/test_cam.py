"""
Hardware test: Camera capture.

Captures a single JPEG frame from the default webcam and saves it to disk.
Run this to verify your camera is working before using the full assistant.

Usage:
    python tests/test_cam.py
"""

import sys
import os

# Add project root to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from edge.camera_capture import capture_frame, save_frame, preprocess_frame, frame_to_base64


def main():
    print("=" * 50)
    print("  Camera Hardware Test")
    print("=" * 50)

    try:
        # 1. Capture a frame
        frame = capture_frame(camera_index=0)
        print(f"  ✅ Frame captured: {frame.shape}")

        # 2. Save raw frame
        save_frame(frame, "test_capture_raw.jpg")

        # 3. Preprocess (resize + compress)
        jpeg_bytes = preprocess_frame(frame, grayscale=False, max_width=800, jpeg_quality=75)
        print(f"  ✅ Preprocessed: {len(jpeg_bytes)} bytes")

        # 4. Base64 encode (what gets sent to Claude)
        b64 = frame_to_base64(jpeg_bytes)
        print(f"  ✅ Base64 length: {len(b64)} chars")

        # 5. Save preprocessed version
        with open("test_capture_processed.jpg", "wb") as f:
            f.write(jpeg_bytes)
        print("  ✅ Saved: test_capture_processed.jpg")

        print("\n🎉 Camera test PASSED!")

    except ImportError as e:
        print(f"\n❌ Missing dependency: {e}")
        print("   Run: pip install opencv-python")
        sys.exit(1)

    except RuntimeError as e:
        print(f"\n❌ Camera error: {e}")
        print("   Check that a camera is connected and not in use by another app.")
        sys.exit(1)


if __name__ == "__main__":
    main()
