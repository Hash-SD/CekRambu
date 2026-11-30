"""Validation and cached decoding for uploaded traffic sign images."""

import hashlib
from io import BytesIO

from PIL import Image, ImageOps, UnidentifiedImageError

from app.config import MAX_UPLOAD_BYTES


def get_image_digest(data: bytes) -> str:
    """Compute a fast SHA-256 hex digest for uploaded image bytes."""
    return hashlib.sha256(data).hexdigest()


def decode_image_bytes(data: bytes) -> Image.Image:
    """Validate and decode raw image bytes into an RGB PIL Image."""
    if len(data) > MAX_UPLOAD_BYTES:
        raise ValueError("Ukuran gambar melebihi batas 5 MB.")
    try:
        image = Image.open(BytesIO(data))
        if image.format not in {"JPEG", "PNG"}:
            raise ValueError("Gambar tidak valid. Gunakan JPG atau PNG.")
        image.verify()
        decoded = Image.open(BytesIO(data))
        decoded = ImageOps.exif_transpose(decoded)
        return decoded.convert("RGB")
    except (UnidentifiedImageError, Image.DecompressionBombError, OSError, ValueError) as exc:
        raise ValueError("Gambar tidak valid. Gunakan JPG atau PNG.") from exc


def read_image(uploaded_file) -> Image.Image:
    """Read and validate an uploaded file object into an RGB PIL Image."""
    return decode_image_bytes(uploaded_file.getvalue())
