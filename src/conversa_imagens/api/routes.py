from typing import Annotated
from urllib.parse import quote

from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from fastapi.responses import Response
from starlette.concurrency import run_in_threadpool

from conversa_imagens import config
from conversa_imagens.core.converter import InvalidImageError, convert_image
from conversa_imagens.core.formats import FORMAT_SPECS
from conversa_imagens.core.models import ConversionOptions, ConvertedImage, FormatsResponse

router = APIRouter(prefix="/api")


@router.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@router.get("/formats", response_model=FormatsResponse)
def list_formats() -> FormatsResponse:
    return FormatsResponse(formats=list(FORMAT_SPECS.values()))


@router.post("/convert")
async def convert(
    file: Annotated[UploadFile, File()],
    options: Annotated[ConversionOptions, Form()],
) -> Response:
    data = await _read_limited(file)
    try:
        result = await run_in_threadpool(
            convert_image,
            data,
            file.filename or "",
            options,
        )
    except InvalidImageError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return Response(
        content=result.data,
        media_type=result.media_type,
        headers=_result_headers(result),
    )


async def _read_limited(file: UploadFile) -> bytes:
    limit = config.MAX_UPLOAD_BYTES
    buffer = bytearray()
    while chunk := await file.read(config.UPLOAD_CHUNK_BYTES):
        buffer.extend(chunk)
        if len(buffer) > limit:
            raise HTTPException(
                status_code=413,
                detail="Arquivo excede o limite de upload.",
            )
    return bytes(buffer)


def _result_headers(result: ConvertedImage) -> dict[str, str]:
    return {
        "Content-Disposition": _content_disposition(result.filename),
        "X-Output-Width": str(result.width),
        "X-Output-Height": str(result.height),
        "X-Output-Filename": quote(result.filename, safe=""),
    }


def _content_disposition(filename: str) -> str:
    ascii_name = filename.encode("ascii", "replace").decode("ascii").replace('"', "_")
    encoded_name = quote(filename, safe="")
    return f"attachment; filename=\"{ascii_name}\"; filename*=UTF-8''{encoded_name}"
