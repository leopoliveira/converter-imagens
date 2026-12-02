from collections.abc import Callable
from io import BytesIO
from typing import Any

import pytest
from PIL import Image

from conversa_imagens.core.models import ConversionOptions, OutputFormat

Encoder = Callable[..., bytes]
OptionsFactory = Callable[..., ConversionOptions]

EXIF_ORIENTATION_TAG = 0x0112
EXIF_MAKE_TAG = 0x010F


@pytest.fixture
def encode() -> Encoder:
    def _encode(image: Image.Image, fmt: str = "PNG", **kwargs: Any) -> bytes:
        buffer = BytesIO()
        image.save(buffer, format=fmt, **kwargs)
        return buffer.getvalue()

    return _encode


@pytest.fixture
def options_for() -> OptionsFactory:
    def _options(fmt: OutputFormat = OutputFormat.PNG, **kwargs: Any) -> ConversionOptions:
        return ConversionOptions(format=fmt, **kwargs)

    return _options


@pytest.fixture
def rgb_image() -> Image.Image:
    return Image.new("RGB", (120, 80), (200, 60, 30))


@pytest.fixture
def noisy_rgb_image() -> Image.Image:
    return Image.effect_noise((256, 256), 64).convert("RGB")


@pytest.fixture
def rgba_image() -> Image.Image:
    image = Image.new("RGBA", (64, 48), (10, 120, 200, 128))
    image.putpixel((0, 0), (10, 120, 200, 0))
    return image


@pytest.fixture
def large_rgb_image() -> Image.Image:
    return Image.new("RGB", (3000, 2000), (90, 180, 70))


@pytest.fixture
def oriented_jpeg(encode: Encoder) -> bytes:
    exif = Image.Exif()
    exif[EXIF_ORIENTATION_TAG] = 6
    return encode(Image.new("RGB", (40, 20), (255, 0, 0)), "JPEG", exif=exif.tobytes())


@pytest.fixture
def exif_jpeg(encode: Encoder) -> bytes:
    exif = Image.Exif()
    exif[EXIF_MAKE_TAG] = "Acme"
    return encode(Image.new("RGB", (40, 20), (0, 255, 0)), "JPEG", exif=exif.tobytes())
