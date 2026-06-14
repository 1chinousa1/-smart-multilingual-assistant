"""
Image utility functions for encoding, decoding, and file operations.
"""

import base64
from pathlib import Path


def image_file_to_base64(image_path: str) -> str:
    """Read an image file from disk and return its base64 encoding."""
    path = Path(image_path)
    if not path.exists():
        raise FileNotFoundError(f"Image not found: {path}")

    with open(path, "rb") as f:
        raw = f.read()

    encoded = base64.standard_b64encode(raw).decode("utf-8")
    print(f"🖼️  Encoded {path.name}: {len(raw) / 1024:.1f} KB → {len(encoded)} chars base64")
    return encoded


def base64_to_bytes(b64_string: str) -> bytes:
    """Decode a base64 string back to raw bytes."""
    return base64.standard_b64decode(b64_string)


def get_media_type(image_path: str) -> str:
    """Infer MIME type from file extension."""
    ext = Path(image_path).suffix.lower()
    mime_map = {
        ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg",
        ".png": "image/png",
        ".gif": "image/gif",
        ".webp": "image/webp",
    }
    return mime_map.get(ext, "image/jpeg")
