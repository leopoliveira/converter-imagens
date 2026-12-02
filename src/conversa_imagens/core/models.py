from dataclasses import dataclass
from enum import StrEnum
from typing import Annotated, Any, Self

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from conversa_imagens.config import MAX_DIMENSION


class OutputFormat(StrEnum):
    PNG = "png"
    JPEG = "jpeg"
    WEBP = "webp"
    BMP = "bmp"
    TIFF = "tiff"
    GIF = "gif"


class ResizeMode(StrEnum):
    NONE = "none"
    PERCENT = "percent"
    DIMENSIONS = "dimensions"


ALLOWED_ROTATIONS: frozenset[int] = frozenset({0, 90, 180, 270})

Dimension = Annotated[int, Field(ge=1, le=MAX_DIMENSION)]


class ConversionOptions(BaseModel):
    model_config = ConfigDict(frozen=True)

    format: OutputFormat
    quality: Annotated[int, Field(ge=1, le=100)] = 85
    resize_mode: ResizeMode = ResizeMode.NONE
    scale_percent: Annotated[int, Field(ge=1, le=1000)] = 100
    width: Dimension | None = None
    height: Dimension | None = None
    keep_aspect: bool = True
    rotate: int = 0
    flip_horizontal: bool = False
    flip_vertical: bool = False
    strip_metadata: bool = False
    grayscale: bool = False
    sharpness: Annotated[int, Field(ge=0, le=100)] = 0
    brightness: Annotated[int, Field(ge=-100, le=100)] = 0
    contrast: Annotated[int, Field(ge=-100, le=100)] = 0
    saturation: Annotated[int, Field(ge=-100, le=100)] = 0

    @field_validator("width", "height", mode="before")
    @classmethod
    def _blank_as_none(cls, value: Any) -> Any:
        if isinstance(value, str) and not value.strip():
            return None
        return value

    @field_validator("rotate")
    @classmethod
    def _check_rotation(cls, value: int) -> int:
        if value not in ALLOWED_ROTATIONS:
            raise ValueError("rotate deve ser 0, 90, 180 ou 270")
        return value

    @model_validator(mode="after")
    def _check_dimensions_present(self) -> Self:
        if self.resize_mode is ResizeMode.DIMENSIONS and self.width is None and self.height is None:
            raise ValueError("Informe largura ou altura para redimensionar por dimensões")
        return self


class FormatInfo(BaseModel):
    id: OutputFormat
    label: str
    media_type: str
    extension: str
    supports_quality: bool


class FormatsResponse(BaseModel):
    formats: list[FormatInfo]


@dataclass(frozen=True, slots=True)
class ConvertedImage:
    data: bytes
    filename: str
    media_type: str
    width: int
    height: int
