from typing import Final

from conversa_imagens.core.models import FormatInfo, OutputFormat

FORMAT_SPECS: Final[dict[OutputFormat, FormatInfo]] = {
    OutputFormat.PNG: FormatInfo(
        id=OutputFormat.PNG,
        label="PNG",
        media_type="image/png",
        extension="png",
        supports_quality=False,
    ),
    OutputFormat.JPEG: FormatInfo(
        id=OutputFormat.JPEG,
        label="JPEG",
        media_type="image/jpeg",
        extension="jpg",
        supports_quality=True,
    ),
    OutputFormat.WEBP: FormatInfo(
        id=OutputFormat.WEBP,
        label="WebP",
        media_type="image/webp",
        extension="webp",
        supports_quality=True,
    ),
    OutputFormat.BMP: FormatInfo(
        id=OutputFormat.BMP,
        label="BMP",
        media_type="image/bmp",
        extension="bmp",
        supports_quality=False,
    ),
    OutputFormat.TIFF: FormatInfo(
        id=OutputFormat.TIFF,
        label="TIFF",
        media_type="image/tiff",
        extension="tiff",
        supports_quality=False,
    ),
    OutputFormat.GIF: FormatInfo(
        id=OutputFormat.GIF,
        label="GIF",
        media_type="image/gif",
        extension="gif",
        supports_quality=False,
    ),
}
