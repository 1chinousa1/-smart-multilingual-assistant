"""
Camera capture module with preprocessing for OCR and cloud transmission.

Captures frames via OpenCV, applies grayscale/crop/compression,
and optionally runs Tesseract OCR for text extraction.
"""

import base64
import io
from pathlib import Path

try:
    import cv2
    HAS_CV2 = True
except ImportError:
    HAS_CV2 = False

try:
    from PIL import Image
    HAS_PIL = True
except ImportError:
    HAS_PIL = False

try:
    import pytesseract
    HAS_TESSERACT = True
except ImportError:
    HAS_TESSERACT = False


def capture_frame(camera_index: int = 0) -> "cv2.Mat":
    """Capture a single frame from the webcam. Returns a BGR numpy array."""
    if not HAS_CV2:
        raise ImportError("opencv-python is required: pip install opencv-python")

    cap = cv2.VideoCapture(camera_index)
    if not cap.isOpened():
        raise RuntimeError(f"Cannot open camera at index {camera_index}")

    ret, frame = cap.read()
    cap.release()

    if not ret:
        raise RuntimeError("Failed to capture frame from camera")

    print(f"📷 Captured frame: {frame.shape[1]}x{frame.shape[0]}")
    return frame


def preprocess_frame(
    frame: "cv2.Mat",
    grayscale: bool = False,
    max_width: int = 1024,
    jpeg_quality: int = 80,
) -> bytes:
    """
    Preprocess a captured frame for transmission:
    - Optional grayscale conversion
    - Resize if wider than max_width (preserves aspect ratio)
    - JPEG compression at specified quality

    Returns:
        JPEG image bytes.
    """
    if not HAS_CV2:
        raise ImportError("opencv-python is required")

    img = frame.copy()

    if grayscale:
        img = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        # Convert back to 3-channel for consistent JPEG encoding
        img = cv2.cvtColor(img, cv2.COLOR_GRAY2BGR)

    # Resize if too large
    h, w = img.shape[:2]
    if w > max_width:
        scale = max_width / w
        new_w = max_width
        new_h = int(h * scale)
        img = cv2.resize(img, (new_w, new_h), interpolation=cv2.INTER_AREA)
        print(f"📐 Resized: {w}x{h} → {new_w}x{new_h}")

    # Encode as JPEG
    encode_params = [cv2.IMWRITE_JPEG_QUALITY, jpeg_quality]
    success, buffer = cv2.imencode(".jpg", img, encode_params)
    if not success:
        raise RuntimeError("JPEG encoding failed")

    jpeg_bytes = buffer.tobytes()
    print(f"📦 JPEG size: {len(jpeg_bytes) / 1024:.1f} KB")
    return jpeg_bytes


def frame_to_base64(jpeg_bytes: bytes) -> str:
    """Encode JPEG bytes as a base64 string for API transmission."""
    return base64.standard_b64encode(jpeg_bytes).decode("utf-8")


def run_ocr(frame: "cv2.Mat") -> str:
    """
    Run Tesseract OCR on a captured frame.
    Returns extracted text string.
    """
    if not HAS_TESSERACT:
        raise ImportError("pytesseract is required: pip install pytesseract")
    if not HAS_CV2:
        raise ImportError("opencv-python is required")

    # Convert to grayscale for better OCR accuracy
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    # Apply threshold to clean up the image
    _, thresh = cv2.threshold(gray, 150, 255, cv2.THRESH_BINARY)

    text = pytesseract.image_to_string(thresh).strip()
    print(f"🔤 OCR result: {text[:80]}{'...' if len(text) > 80 else ''}")
    return text


def save_frame(frame: "cv2.Mat", path: str = "capture.jpg") -> Path:
    """Save a frame to disk as JPEG."""
    if not HAS_CV2:
        raise ImportError("opencv-python is required")

    cv2.imwrite(path, frame)
    p = Path(path)
    print(f"💾 Saved frame to {p.absolute()}")
    return p
