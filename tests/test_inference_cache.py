"""Regression checks for cached inference artifacts."""

from io import BytesIO

from PIL import Image

from app.main import cached_encode_png


def test_png_export_changes_when_checkpoint_version_changes():
    cached_encode_png.clear()
    red = Image.new("RGB", (2, 2), "red")
    blue = Image.new("RGB", (2, 2), "blue")

    first_png = cached_encode_png("same-upload", 0.25, 1, red)
    second_png = cached_encode_png("same-upload", 0.25, 2, blue)

    assert Image.open(BytesIO(first_png)).getpixel((0, 0)) == (255, 0, 0)
    assert Image.open(BytesIO(second_png)).getpixel((0, 0)) == (0, 0, 255)
