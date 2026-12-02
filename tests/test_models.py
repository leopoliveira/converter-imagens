import pytest
from pydantic import ValidationError

from conversa_imagens import config
from conversa_imagens.core.formats import FORMAT_SPECS
from conversa_imagens.core.models import ConversionOptions, OutputFormat, ResizeMode


def test_format_specs_follow_contract_order() -> None:
    assert [spec.id for spec in FORMAT_SPECS.values()] == [
        OutputFormat.PNG,
        OutputFormat.JPEG,
        OutputFormat.WEBP,
        OutputFormat.BMP,
        OutputFormat.TIFF,
        OutputFormat.GIF,
    ]


def test_only_jpeg_and_webp_support_quality() -> None:
    supporting = {spec.id for spec in FORMAT_SPECS.values() if spec.supports_quality}
    assert supporting == {OutputFormat.JPEG, OutputFormat.WEBP}


def test_defaults() -> None:
    options = ConversionOptions(format=OutputFormat.PNG)
    assert options.quality == 85
    assert options.resize_mode is ResizeMode.NONE
    assert options.scale_percent == 100
    assert options.keep_aspect is True
    assert options.rotate == 0
    assert options.strip_metadata is False
    assert options.sharpness == 0
    assert options.brightness == 0
    assert options.contrast == 0
    assert options.saturation == 0


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("sharpness", -1),
        ("sharpness", 101),
        ("brightness", -101),
        ("brightness", 101),
        ("contrast", -101),
        ("contrast", 101),
        ("saturation", -101),
        ("saturation", 101),
    ],
)
def test_enhancement_out_of_range_is_rejected(field: str, value: int) -> None:
    with pytest.raises(ValidationError):
        ConversionOptions.model_validate({"format": "png", field: value})


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("sharpness", 100),
        ("brightness", -100),
        ("brightness", 100),
        ("contrast", -100),
        ("contrast", 100),
        ("saturation", -100),
        ("saturation", 100),
    ],
)
def test_enhancement_limits_are_inclusive(field: str, value: int) -> None:
    options = ConversionOptions.model_validate({"format": "png", field: value})
    assert getattr(options, field) == value


@pytest.mark.parametrize("rotate", [0, 90, 180, 270])
def test_valid_rotations_are_accepted(rotate: int) -> None:
    assert ConversionOptions(format=OutputFormat.PNG, rotate=rotate).rotate == rotate


@pytest.mark.parametrize("rotate", [45, -90, 360])
def test_invalid_rotation_is_rejected(rotate: int) -> None:
    with pytest.raises(ValidationError, match="rotate"):
        ConversionOptions(format=OutputFormat.PNG, rotate=rotate)


def test_dimensions_mode_requires_a_size() -> None:
    with pytest.raises(ValidationError, match="largura ou altura"):
        ConversionOptions(format=OutputFormat.PNG, resize_mode=ResizeMode.DIMENSIONS)


def test_dimensions_mode_accepts_single_size() -> None:
    options = ConversionOptions(
        format=OutputFormat.PNG,
        resize_mode=ResizeMode.DIMENSIONS,
        height=100,
    )
    assert options.width is None
    assert options.height == 100


def test_blank_dimension_strings_become_none() -> None:
    options = ConversionOptions.model_validate(
        {"format": "png", "resize_mode": "dimensions", "width": "   ", "height": "50"},
    )
    assert options.width is None
    assert options.height == 50


@pytest.mark.parametrize("quality", [0, 101])
def test_quality_bounds(quality: int) -> None:
    with pytest.raises(ValidationError):
        ConversionOptions(format=OutputFormat.JPEG, quality=quality)


@pytest.mark.parametrize("quality", [1, 100])
def test_quality_limits_are_inclusive(quality: int) -> None:
    assert ConversionOptions(format=OutputFormat.JPEG, quality=quality).quality == quality


@pytest.mark.parametrize("scale", [0, 1001])
def test_scale_percent_bounds(scale: int) -> None:
    with pytest.raises(ValidationError):
        ConversionOptions(
            format=OutputFormat.PNG,
            resize_mode=ResizeMode.PERCENT,
            scale_percent=scale,
        )


def test_dimension_above_maximum_is_rejected() -> None:
    with pytest.raises(ValidationError):
        ConversionOptions(
            format=OutputFormat.PNG,
            resize_mode=ResizeMode.DIMENSIONS,
            width=config.MAX_DIMENSION + 1,
        )


def test_unknown_format_is_rejected() -> None:
    with pytest.raises(ValidationError):
        ConversionOptions.model_validate({"format": "svg"})
