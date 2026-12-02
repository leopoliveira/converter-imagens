from io import BytesIO

import pytest
from PIL import Image

from conversa_imagens import config
from conversa_imagens.core.converter import InvalidImageError, convert_image
from conversa_imagens.core.models import ConversionOptions, OutputFormat
from tests.conftest import EXIF_MAKE_TAG, EXIF_ORIENTATION_TAG, Encoder, OptionsFactory

PILLOW_NAMES = [
    (OutputFormat.PNG, "PNG"),
    (OutputFormat.JPEG, "JPEG"),
    (OutputFormat.WEBP, "WEBP"),
    (OutputFormat.BMP, "BMP"),
    (OutputFormat.TIFF, "TIFF"),
    (OutputFormat.GIF, "GIF"),
]


def reopen(data: bytes) -> Image.Image:
    image = Image.open(BytesIO(data))
    image.load()
    return image


@pytest.mark.parametrize(("fmt", "pillow_name"), PILLOW_NAMES)
def test_every_format_round_trips(
    fmt: OutputFormat,
    pillow_name: str,
    rgb_image: Image.Image,
    encode: Encoder,
    options_for: OptionsFactory,
) -> None:
    result = convert_image(encode(rgb_image), "foto.png", options_for(fmt))

    reopened = reopen(result.data)
    assert reopened.format == pillow_name
    assert reopened.size == (120, 80)
    assert result.width == 120
    assert result.height == 80
    assert result.media_type.startswith("image/")


def test_jpeg_quality_changes_size(
    noisy_rgb_image: Image.Image,
    encode: Encoder,
    options_for: OptionsFactory,
) -> None:
    source = encode(noisy_rgb_image)
    low = convert_image(source, "a.png", options_for(OutputFormat.JPEG, quality=10))
    high = convert_image(source, "a.png", options_for(OutputFormat.JPEG, quality=95))
    assert len(low.data) < len(high.data)


def test_rgba_to_jpeg_becomes_rgb(
    rgba_image: Image.Image,
    encode: Encoder,
    options_for: OptionsFactory,
) -> None:
    result = convert_image(encode(rgba_image), "a.png", options_for(OutputFormat.JPEG))
    assert reopen(result.data).mode == "RGB"


def test_rgba_to_bmp_becomes_rgb(
    rgba_image: Image.Image,
    encode: Encoder,
    options_for: OptionsFactory,
) -> None:
    result = convert_image(encode(rgba_image), "a.png", options_for(OutputFormat.BMP))
    assert reopen(result.data).mode == "RGB"


def test_png_keeps_alpha(
    rgba_image: Image.Image,
    encode: Encoder,
    options_for: OptionsFactory,
) -> None:
    result = convert_image(encode(rgba_image), "a.png", options_for(OutputFormat.PNG))
    assert reopen(result.data).mode == "RGBA"


def test_webp_keeps_alpha(
    rgba_image: Image.Image,
    encode: Encoder,
    options_for: OptionsFactory,
) -> None:
    result = convert_image(encode(rgba_image), "a.png", options_for(OutputFormat.WEBP))
    assert reopen(result.data).mode == "RGBA"


def test_gif_keeps_transparency(
    rgba_image: Image.Image,
    encode: Encoder,
    options_for: OptionsFactory,
) -> None:
    result = convert_image(encode(rgba_image), "a.png", options_for(OutputFormat.GIF))
    reopened = reopen(result.data)
    assert "transparency" in reopened.info


def test_gif_from_rgb_is_palette(
    rgb_image: Image.Image,
    encode: Encoder,
    options_for: OptionsFactory,
) -> None:
    result = convert_image(encode(rgb_image), "a.png", options_for(OutputFormat.GIF))
    assert reopen(result.data).mode == "P"


def test_palette_source_is_accepted(
    rgb_image: Image.Image,
    encode: Encoder,
    options_for: OptionsFactory,
) -> None:
    palette_image = rgb_image.convert("P", palette=Image.Palette.ADAPTIVE)
    result = convert_image(encode(palette_image), "a.png", options_for(OutputFormat.PNG))
    assert reopen(result.data).format == "PNG"


def test_grayscale_jpeg_is_l_mode(
    rgb_image: Image.Image,
    encode: Encoder,
    options_for: OptionsFactory,
) -> None:
    result = convert_image(
        encode(rgb_image),
        "a.png",
        options_for(OutputFormat.JPEG, grayscale=True),
    )
    assert reopen(result.data).mode == "L"


def test_grayscale_with_alpha_is_la_mode(
    rgba_image: Image.Image,
    encode: Encoder,
    options_for: OptionsFactory,
) -> None:
    result = convert_image(
        encode(rgba_image),
        "a.png",
        options_for(OutputFormat.PNG, grayscale=True),
    )
    assert reopen(result.data).mode == "LA"


def test_rotate_90_swaps_dimensions(
    rgb_image: Image.Image,
    encode: Encoder,
    options_for: OptionsFactory,
) -> None:
    result = convert_image(encode(rgb_image), "a.png", options_for(rotate=90))
    assert reopen(result.data).size == (80, 120)
    assert (result.width, result.height) == (80, 120)


def test_rotate_270_swaps_dimensions(
    rgb_image: Image.Image,
    encode: Encoder,
    options_for: OptionsFactory,
) -> None:
    result = convert_image(encode(rgb_image), "a.png", options_for(rotate=270))
    assert reopen(result.data).size == (80, 120)


def test_rotate_180_keeps_dimensions(
    rgb_image: Image.Image,
    encode: Encoder,
    options_for: OptionsFactory,
) -> None:
    result = convert_image(encode(rgb_image), "a.png", options_for(rotate=180))
    assert reopen(result.data).size == (120, 80)


def test_rotate_90_is_clockwise(encode: Encoder, options_for: OptionsFactory) -> None:
    source = Image.new("RGB", (4, 2), (0, 0, 0))
    source.putpixel((0, 0), (255, 0, 0))
    result = convert_image(encode(source), "a.png", options_for(rotate=90))
    rotated = reopen(result.data)
    assert rotated.getpixel((1, 0)) == (255, 0, 0)


def test_flip_horizontal_moves_pixel(encode: Encoder, options_for: OptionsFactory) -> None:
    source = Image.new("RGB", (4, 3), (0, 0, 0))
    source.putpixel((0, 0), (255, 0, 0))
    result = convert_image(encode(source), "a.png", options_for(flip_horizontal=True))
    assert reopen(result.data).getpixel((3, 0)) == (255, 0, 0)


def test_flip_vertical_moves_pixel(encode: Encoder, options_for: OptionsFactory) -> None:
    source = Image.new("RGB", (4, 3), (0, 0, 0))
    source.putpixel((0, 0), (255, 0, 0))
    result = convert_image(encode(source), "a.png", options_for(flip_vertical=True))
    assert reopen(result.data).getpixel((0, 2)) == (255, 0, 0)


def test_both_flips_move_pixel_to_opposite_corner(
    encode: Encoder,
    options_for: OptionsFactory,
) -> None:
    source = Image.new("RGB", (4, 3), (0, 0, 0))
    source.putpixel((0, 0), (255, 0, 0))
    result = convert_image(
        encode(source),
        "a.png",
        options_for(flip_horizontal=True, flip_vertical=True),
    )
    assert reopen(result.data).getpixel((3, 2)) == (255, 0, 0)


def test_percent_resize(
    rgb_image: Image.Image,
    encode: Encoder,
    options_for: OptionsFactory,
) -> None:
    result = convert_image(
        encode(rgb_image),
        "a.png",
        options_for(resize_mode="percent", scale_percent=50),
    )
    assert reopen(result.data).size == (60, 40)


def test_percent_resize_never_goes_below_one_pixel(
    encode: Encoder,
    options_for: OptionsFactory,
) -> None:
    source = Image.new("RGB", (4, 4), (1, 2, 3))
    result = convert_image(
        encode(source),
        "a.png",
        options_for(resize_mode="percent", scale_percent=1),
    )
    assert reopen(result.data).size == (1, 1)


def test_percent_resize_can_upscale(
    rgb_image: Image.Image,
    encode: Encoder,
    options_for: OptionsFactory,
) -> None:
    result = convert_image(
        encode(rgb_image),
        "a.png",
        options_for(resize_mode="percent", scale_percent=200),
    )
    assert reopen(result.data).size == (240, 160)


def test_dimensions_keep_aspect_fits_inside_box(
    rgb_image: Image.Image,
    encode: Encoder,
    options_for: OptionsFactory,
) -> None:
    result = convert_image(
        encode(rgb_image),
        "a.png",
        options_for(resize_mode="dimensions", width=60, height=60),
    )
    assert reopen(result.data).size == (60, 40)


def test_dimensions_without_keep_aspect_uses_exact_box(
    rgb_image: Image.Image,
    encode: Encoder,
    options_for: OptionsFactory,
) -> None:
    result = convert_image(
        encode(rgb_image),
        "a.png",
        options_for(resize_mode="dimensions", width=60, height=60, keep_aspect=False),
    )
    assert reopen(result.data).size == (60, 60)


def test_single_width_keep_aspect_upscales_proportionally(
    rgb_image: Image.Image,
    encode: Encoder,
    options_for: OptionsFactory,
) -> None:
    result = convert_image(
        encode(rgb_image),
        "a.png",
        options_for(resize_mode="dimensions", width=240),
    )
    assert reopen(result.data).size == (240, 160)


def test_single_height_keep_aspect_downscales_proportionally(
    rgb_image: Image.Image,
    encode: Encoder,
    options_for: OptionsFactory,
) -> None:
    result = convert_image(
        encode(rgb_image),
        "a.png",
        options_for(resize_mode="dimensions", height=40),
    )
    assert reopen(result.data).size == (60, 40)


def test_single_width_without_keep_aspect_keeps_height(
    rgb_image: Image.Image,
    encode: Encoder,
    options_for: OptionsFactory,
) -> None:
    result = convert_image(
        encode(rgb_image),
        "a.png",
        options_for(resize_mode="dimensions", width=30, keep_aspect=False),
    )
    assert reopen(result.data).size == (30, 80)


def test_single_height_without_keep_aspect_keeps_width(
    rgb_image: Image.Image,
    encode: Encoder,
    options_for: OptionsFactory,
) -> None:
    result = convert_image(
        encode(rgb_image),
        "a.png",
        options_for(resize_mode="dimensions", height=10, keep_aspect=False),
    )
    assert reopen(result.data).size == (120, 10)


def test_large_image_percent_resize(
    large_rgb_image: Image.Image,
    encode: Encoder,
    options_for: OptionsFactory,
) -> None:
    result = convert_image(
        encode(large_rgb_image),
        "grande.png",
        options_for(OutputFormat.JPEG, resize_mode="percent", scale_percent=10),
    )
    assert reopen(result.data).size == (300, 200)


def test_exif_is_kept_by_default(
    exif_jpeg: bytes,
    options_for: OptionsFactory,
) -> None:
    result = convert_image(exif_jpeg, "a.jpg", options_for(OutputFormat.PNG))
    assert reopen(result.data).getexif().get(EXIF_MAKE_TAG) == "Acme"


def test_strip_metadata_removes_exif(
    exif_jpeg: bytes,
    options_for: OptionsFactory,
) -> None:
    result = convert_image(
        exif_jpeg,
        "a.jpg",
        options_for(OutputFormat.PNG, strip_metadata=True),
    )
    assert reopen(result.data).getexif().get(EXIF_MAKE_TAG) is None


def test_exif_orientation_is_applied(
    oriented_jpeg: bytes,
    options_for: OptionsFactory,
) -> None:
    result = convert_image(oriented_jpeg, "a.jpg", options_for(OutputFormat.PNG))
    reopened = reopen(result.data)
    assert reopened.size == (20, 40)
    assert reopened.getexif().get(EXIF_ORIENTATION_TAG, 1) == 1


def test_icc_profile_is_kept_and_stripped(
    encode: Encoder,
    options_for: OptionsFactory,
) -> None:
    profile = b"fake-icc-profile-bytes"
    source = encode(Image.new("RGB", (16, 16), (1, 2, 3)), "JPEG", icc_profile=profile)

    kept = convert_image(source, "a.jpg", options_for(OutputFormat.PNG))
    assert reopen(kept.data).info.get("icc_profile") == profile

    stripped = convert_image(
        source,
        "a.jpg",
        options_for(OutputFormat.PNG, strip_metadata=True),
    )
    assert "icc_profile" not in reopen(stripped.data).info


def test_invalid_bytes_raise(options_for: OptionsFactory) -> None:
    with pytest.raises(InvalidImageError):
        convert_image(b"isto nao e uma imagem", "a.png", options_for())


def test_empty_bytes_raise(options_for: OptionsFactory) -> None:
    with pytest.raises(InvalidImageError, match="vazio"):
        convert_image(b"", "a.png", options_for())


def test_truncated_image_raises(
    rgb_image: Image.Image,
    encode: Encoder,
    options_for: OptionsFactory,
) -> None:
    truncated = encode(rgb_image)[:40]
    with pytest.raises(InvalidImageError):
        convert_image(truncated, "a.png", options_for())


def test_decompression_bomb_raises(
    monkeypatch: pytest.MonkeyPatch,
    rgb_image: Image.Image,
    encode: Encoder,
    options_for: OptionsFactory,
) -> None:
    monkeypatch.setattr(config, "MAX_IMAGE_PIXELS", 100)
    with pytest.raises(InvalidImageError):
        convert_image(encode(rgb_image), "a.png", options_for())


def test_output_pixel_budget_is_enforced(
    monkeypatch: pytest.MonkeyPatch,
    rgb_image: Image.Image,
    encode: Encoder,
    options_for: OptionsFactory,
) -> None:
    monkeypatch.setattr(config, "MAX_IMAGE_PIXELS", 20_000)
    with pytest.raises(InvalidImageError, match="pixels"):
        convert_image(
            encode(rgb_image),
            "a.png",
            options_for(resize_mode="percent", scale_percent=1000),
        )


@pytest.mark.parametrize(
    ("original", "expected"),
    [
        ("foto.final.PNG", "foto.final.webp"),
        ("", "imagem.webp"),
        ("C:\\pasta\\a.png", "a.webp"),
    ],
)
def test_output_filename_uses_stem(
    original: str,
    expected: str,
    rgb_image: Image.Image,
    encode: Encoder,
    options_for: OptionsFactory,
) -> None:
    result = convert_image(encode(rgb_image), original, options_for(OutputFormat.WEBP))
    assert result.filename == expected


def test_jpeg_output_extension_is_jpg(
    rgb_image: Image.Image,
    encode: Encoder,
    options_for: OptionsFactory,
) -> None:
    result = convert_image(encode(rgb_image), "a.png", options_for(OutputFormat.JPEG))
    assert result.filename == "a.jpg"
    assert result.media_type == "image/jpeg"


def test_conversion_options_are_not_mutated(
    rgb_image: Image.Image,
    encode: Encoder,
) -> None:
    options = ConversionOptions(format=OutputFormat.PNG, rotate=90)
    convert_image(encode(rgb_image), "a.png", options)
    assert options.rotate == 90
