from io import BytesIO
from pathlib import PureWindowsPath
from typing import Any, Final

from PIL import Image, ImageEnhance, ImageFilter, ImageOps, UnidentifiedImageError

from conversa_imagens import config
from conversa_imagens.core.formats import FORMAT_SPECS
from conversa_imagens.core.models import (
    ConversionOptions,
    ConvertedImage,
    OutputFormat,
    ResizeMode,
)

WHITE: Final[tuple[int, int, int, int]] = (255, 255, 255, 255)
DEFAULT_STEM: Final = "imagem"
PALETTE_COLORS: Final = 256
TRANSPARENT_INDEX: Final = 255
WEBP_METHOD: Final = 6
SHARPNESS_RADIUS: Final = 2
SHARPNESS_PERCENT_FACTOR: Final = 3
SHARPNESS_THRESHOLD: Final = 3
ALPHA_COLOR_MODES: Final[dict[str, str]] = {"RGBA": "RGB", "LA": "L"}
GRAYSCALE_MODES: Final = frozenset({"L", "LA"})
JPEG_OR_BMP_FLATTEN: Final = frozenset({OutputFormat.JPEG, OutputFormat.BMP})
METADATA_FORMATS: Final = frozenset(
    {OutputFormat.JPEG, OutputFormat.WEBP, OutputFormat.PNG, OutputFormat.TIFF}
)
PILLOW_FORMATS: Final[dict[OutputFormat, str]] = {
    OutputFormat.PNG: "PNG",
    OutputFormat.JPEG: "JPEG",
    OutputFormat.WEBP: "WEBP",
    OutputFormat.BMP: "BMP",
    OutputFormat.TIFF: "TIFF",
    OutputFormat.GIF: "GIF",
}
ROTATIONS: Final[dict[int, Image.Transpose]] = {
    90: Image.Transpose.ROTATE_270,
    180: Image.Transpose.ROTATE_180,
    270: Image.Transpose.ROTATE_90,
}


class InvalidImageError(ValueError):
    pass


def convert_image(
    data: bytes,
    original_filename: str,
    options: ConversionOptions,
) -> ConvertedImage:
    if not data:
        raise InvalidImageError("O arquivo enviado está vazio.")

    source = _open_first_frame(data)
    oriented = ImageOps.exif_transpose(source)
    exif = None if options.strip_metadata else _as_bytes(oriented.info.get("exif"))
    icc = (
        None
        if options.strip_metadata or options.grayscale
        else _as_bytes(oriented.info.get("icc_profile"))
    )
    oriented.info.pop("exif", None)
    oriented.info.pop("icc_profile", None)

    image = _prepare_mode(oriented)
    if options.grayscale:
        image = image.convert("LA" if _has_alpha(image) else "L")
    image = _rotate_and_flip(image, options)
    image = _resize(image, options)
    image = _enhance(image, options)
    image = _adapt_for_format(image, options.format)

    buffer = BytesIO()
    image.save(
        buffer,
        format=PILLOW_FORMATS[options.format],
        **_save_kwargs(options, exif, icc),
    )
    spec = FORMAT_SPECS[options.format]
    width, height = image.size
    return ConvertedImage(
        data=buffer.getvalue(),
        filename=f"{_stem(original_filename)}.{spec.extension}",
        media_type=spec.media_type,
        width=width,
        height=height,
    )


def _open_first_frame(data: bytes) -> Image.Image:
    Image.MAX_IMAGE_PIXELS = config.MAX_IMAGE_PIXELS
    try:
        image = Image.open(BytesIO(data))
        image.load()
    except (
        Image.DecompressionBombError,
        UnidentifiedImageError,
        OSError,
        SyntaxError,
        ValueError,
    ) as exc:
        raise InvalidImageError("Não foi possível ler a imagem enviada.") from exc
    return image


def _as_bytes(value: object) -> bytes | None:
    return value if isinstance(value, bytes) else None


def _stem(original_filename: str) -> str:
    return PureWindowsPath(original_filename).stem or DEFAULT_STEM


def _has_alpha(image: Image.Image) -> bool:
    return image.mode in ("LA", "RGBA", "PA") or "transparency" in image.info


def _prepare_mode(image: Image.Image) -> Image.Image:
    if image.mode in ("L", "LA", "RGB", "RGBA"):
        return image
    return image.convert("RGBA" if _has_alpha(image) else "RGB")


def _rotate_and_flip(image: Image.Image, options: ConversionOptions) -> Image.Image:
    if options.rotate in ROTATIONS:
        image = image.transpose(ROTATIONS[options.rotate])
    if options.flip_horizontal:
        image = image.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    if options.flip_vertical:
        image = image.transpose(Image.Transpose.FLIP_TOP_BOTTOM)
    return image


def _resize(image: Image.Image, options: ConversionOptions) -> Image.Image:
    target = _target_size(image.width, image.height, options)
    if target == image.size:
        return image
    if target[0] * target[1] > config.MAX_IMAGE_PIXELS:
        raise InvalidImageError("As dimensões de saída excedem o limite de pixels.")
    return image.resize(target, Image.Resampling.LANCZOS)


def _target_size(width: int, height: int, options: ConversionOptions) -> tuple[int, int]:
    match options.resize_mode:
        case ResizeMode.PERCENT:
            factor = options.scale_percent / 100
            return _clamp(round(width * factor)), _clamp(round(height * factor))
        case ResizeMode.DIMENSIONS:
            return _fit_dimensions(width, height, options)
        case _:
            return width, height


def _fit_dimensions(
    width: int,
    height: int,
    options: ConversionOptions,
) -> tuple[int, int]:
    box_width, box_height = options.width, options.height
    if options.keep_aspect:
        ratios = []
        if box_width is not None:
            ratios.append(box_width / width)
        if box_height is not None:
            ratios.append(box_height / height)
        scale = min(ratios)
        return _clamp(round(width * scale)), _clamp(round(height * scale))
    return (
        _clamp(box_width if box_width is not None else width),
        _clamp(box_height if box_height is not None else height),
    )


def _clamp(value: int) -> int:
    return max(1, min(value, config.MAX_DIMENSION))


def _enhance(image: Image.Image, options: ConversionOptions) -> Image.Image:
    if not (options.sharpness or options.brightness or options.contrast or options.saturation):
        return image
    if image.mode not in ALPHA_COLOR_MODES:
        return _adjust(image, options)
    alpha = image.getchannel("A")
    enhanced = _adjust(image.convert(ALPHA_COLOR_MODES[image.mode]), options)
    result = enhanced.convert(image.mode)
    result.putalpha(alpha)
    return result


def _adjust(image: Image.Image, options: ConversionOptions) -> Image.Image:
    result = image
    if options.brightness:
        result = ImageEnhance.Brightness(result).enhance(1 + options.brightness / 100)
    if options.contrast:
        result = ImageEnhance.Contrast(result).enhance(1 + options.contrast / 100)
    if options.saturation and result.mode not in GRAYSCALE_MODES:
        result = ImageEnhance.Color(result).enhance(1 + options.saturation / 100)
    if options.sharpness:
        result = result.filter(
            ImageFilter.UnsharpMask(
                radius=SHARPNESS_RADIUS,
                percent=options.sharpness * SHARPNESS_PERCENT_FACTOR,
                threshold=SHARPNESS_THRESHOLD,
            ),
        )
    return result


def _adapt_for_format(image: Image.Image, output: OutputFormat) -> Image.Image:
    if output in JPEG_OR_BMP_FLATTEN:
        return _flatten_on_white(image) if _has_alpha(image) else image
    if output is OutputFormat.GIF:
        return _to_palette(image)
    return image


def _flatten_on_white(image: Image.Image) -> Image.Image:
    rgba = image.convert("RGBA")
    background = Image.new("RGBA", rgba.size, WHITE)
    background.alpha_composite(rgba)
    flat = background.convert("RGB")
    return flat.convert("L") if image.mode in ("L", "LA") else flat


def _to_palette(image: Image.Image) -> Image.Image:
    if not _has_alpha(image):
        return image.convert("RGB").quantize(
            colors=PALETTE_COLORS,
            method=Image.Quantize.MEDIANCUT,
        )
    rgba = image.convert("RGBA")
    transparent_mask = rgba.getchannel("A").point(lambda alpha: 255 if alpha < 128 else 0)
    palette = rgba.convert("RGB").quantize(
        colors=PALETTE_COLORS - 1,
        method=Image.Quantize.MEDIANCUT,
    )
    palette.paste(TRANSPARENT_INDEX, mask=transparent_mask)
    palette.info["transparency"] = TRANSPARENT_INDEX
    return palette


def _save_kwargs(
    options: ConversionOptions,
    exif: bytes | None,
    icc: bytes | None,
) -> dict[str, Any]:
    kwargs: dict[str, Any] = {}
    match options.format:
        case OutputFormat.JPEG:
            kwargs.update(quality=options.quality, optimize=True, progressive=True)
        case OutputFormat.WEBP:
            kwargs.update(quality=options.quality, method=WEBP_METHOD)
        case OutputFormat.PNG:
            kwargs.update(optimize=True)
        case OutputFormat.TIFF:
            kwargs.update(compression="tiff_lzw")
        case _:
            pass
    if options.format in METADATA_FORMATS:
        if exif is not None:
            kwargs["exif"] = exif
        if icc is not None:
            kwargs["icc_profile"] = icc
    return kwargs
