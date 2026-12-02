import socket
from collections.abc import Iterator
from io import BytesIO
from pathlib import Path
from typing import Any
from urllib.parse import unquote

import pytest
import uvicorn
from fastapi.testclient import TestClient
from PIL import Image

from conversa_imagens import config, main
from conversa_imagens.main import create_app
from tests.conftest import Encoder


@pytest.fixture
def client() -> Iterator[TestClient]:
    with TestClient(create_app()) as test_client:
        yield test_client


def convert_request(
    client: TestClient,
    content: bytes,
    filename: str = "foto.png",
    **fields: Any,
) -> Any:
    form: dict[str, Any] = {"format": "png", **fields}
    return client.post(
        "/api/convert",
        data=form,
        files={"file": (filename, content, "application/octet-stream")},
    )


def test_health(client: TestClient) -> None:
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_formats_listing(client: TestClient) -> None:
    response = client.get("/api/formats")
    assert response.status_code == 200
    formats = response.json()["formats"]
    assert [item["id"] for item in formats] == ["png", "jpeg", "webp", "bmp", "tiff", "gif"]
    quality = {item["id"]: item["supports_quality"] for item in formats}
    assert quality == {
        "png": False,
        "jpeg": True,
        "webp": True,
        "bmp": False,
        "tiff": False,
        "gif": False,
    }
    png = formats[0]
    assert png == {
        "id": "png",
        "label": "PNG",
        "media_type": "image/png",
        "extension": "png",
        "supports_quality": False,
    }


def test_convert_success_returns_image_and_headers(
    client: TestClient,
    rgb_image: Image.Image,
    encode: Encoder,
) -> None:
    response = convert_request(
        client,
        encode(rgb_image),
        format="webp",
        resize_mode="dimensions",
        width=60,
        height=60,
    )

    assert response.status_code == 200
    assert response.headers["content-type"] == "image/webp"
    assert response.headers["x-output-width"] == "60"
    assert response.headers["x-output-height"] == "40"
    assert unquote(response.headers["x-output-filename"]) == "foto.webp"
    assert response.headers["content-disposition"].endswith("filename*=UTF-8''foto.webp")
    reopened = Image.open(BytesIO(response.content))
    assert reopened.format == "WEBP"
    assert reopened.size == (60, 40)


def test_convert_defaults_to_no_resize(
    client: TestClient,
    rgb_image: Image.Image,
    encode: Encoder,
) -> None:
    response = convert_request(client, encode(rgb_image), format="jpeg")
    assert response.status_code == 200
    assert response.headers["content-type"] == "image/jpeg"
    assert response.headers["x-output-width"] == "120"
    assert response.headers["content-disposition"] == (
        "attachment; filename=\"foto.jpg\"; filename*=UTF-8''foto.jpg"
    )


def test_convert_with_non_ascii_filename(
    client: TestClient,
    rgb_image: Image.Image,
    encode: Encoder,
) -> None:
    response = convert_request(client, encode(rgb_image), filename="Árvore final.png")

    assert response.status_code == 200
    disposition = response.headers["content-disposition"]
    assert 'filename="?rvore final.png"' in disposition
    assert "filename*=UTF-8''%C3%81rvore%20final.png" in disposition
    assert unquote(response.headers["x-output-filename"]) == "Árvore final.png"


def test_convert_invalid_file_returns_400(client: TestClient) -> None:
    response = convert_request(client, b"nao e imagem")
    assert response.status_code == 400
    assert "detail" in response.json()


def test_convert_empty_file_returns_400(client: TestClient) -> None:
    response = convert_request(client, b"")
    assert response.status_code == 400
    assert "vazio" in response.json()["detail"]


def test_convert_oversize_upload_returns_413(
    monkeypatch: pytest.MonkeyPatch,
    client: TestClient,
    rgb_image: Image.Image,
    encode: Encoder,
) -> None:
    monkeypatch.setattr(config, "MAX_UPLOAD_BYTES", 100)
    response = convert_request(client, encode(rgb_image))
    assert response.status_code == 413


def test_convert_upload_at_limit_is_accepted(
    monkeypatch: pytest.MonkeyPatch,
    client: TestClient,
    rgb_image: Image.Image,
    encode: Encoder,
) -> None:
    content = encode(rgb_image)
    monkeypatch.setattr(config, "MAX_UPLOAD_BYTES", len(content))
    response = convert_request(client, content)
    assert response.status_code == 200


def test_convert_missing_format_returns_422(
    client: TestClient,
    rgb_image: Image.Image,
    encode: Encoder,
) -> None:
    response = client.post(
        "/api/convert",
        files={"file": ("a.png", encode(rgb_image), "image/png")},
    )
    assert response.status_code == 422


@pytest.mark.parametrize(
    "fields",
    [
        {"quality": "0"},
        {"quality": "101"},
        {"rotate": "45"},
        {"resize_mode": "dimensions"},
        {"resize_mode": "bogus"},
        {"scale_percent": "1001"},
        {"width": "0"},
        {"sharpness": "-1"},
        {"brightness": "101"},
        {"contrast": "-101"},
        {"saturation": "101"},
    ],
)
def test_convert_invalid_options_return_422(
    client: TestClient,
    rgb_image: Image.Image,
    encode: Encoder,
    fields: dict[str, str],
) -> None:
    response = convert_request(client, encode(rgb_image), **fields)
    assert response.status_code == 422


def test_convert_accepts_adjustments(
    client: TestClient,
    rgb_image: Image.Image,
    encode: Encoder,
) -> None:
    response = convert_request(
        client,
        encode(rgb_image),
        sharpness="50",
        brightness="20",
        contrast="-10",
        saturation="30",
    )
    assert response.status_code == 200
    assert Image.open(BytesIO(response.content)).size == (120, 80)


def test_convert_missing_file_returns_422(client: TestClient) -> None:
    response = client.post("/api/convert", data={"format": "png"})
    assert response.status_code == 422


def test_convert_applies_options(
    client: TestClient,
    rgb_image: Image.Image,
    encode: Encoder,
) -> None:
    response = convert_request(
        client,
        encode(rgb_image),
        format="png",
        rotate="90",
        grayscale="true",
        flip_horizontal="true",
    )
    assert response.status_code == 200
    reopened = Image.open(BytesIO(response.content))
    assert reopened.size == (80, 120)
    assert reopened.mode == "L"


def test_index_served_when_present(
    monkeypatch: pytest.MonkeyPatch,
    client: TestClient,
    tmp_path: Path,
) -> None:
    index = tmp_path / "index.html"
    index.write_text("<!doctype html><title>teste</title>", encoding="utf-8")
    monkeypatch.setattr(main, "INDEX_FILE", index)
    response = client.get("/")
    assert response.status_code == 200
    assert "teste" in response.text


def test_index_missing_returns_404(
    monkeypatch: pytest.MonkeyPatch,
    client: TestClient,
    tmp_path: Path,
) -> None:
    monkeypatch.setattr(main, "INDEX_FILE", tmp_path / "missing.html")
    response = client.get("/")
    assert response.status_code == 404


def test_run_starts_uvicorn_on_localhost(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: dict[str, Any] = {}

    def fake_run(app: object, **kwargs: Any) -> None:
        calls["app"] = app
        calls.update(kwargs)

    started: list[object] = []

    class FakeThread:
        def __init__(self, target: object, daemon: bool) -> None:
            calls["thread_target"] = target
            calls["daemon"] = daemon

        def start(self) -> None:
            started.append(self)

    monkeypatch.setattr(uvicorn, "run", fake_run)
    monkeypatch.setattr("threading.Thread", FakeThread)
    main.run()
    assert calls["app"] is main.app
    assert calls["host"] == "127.0.0.1"
    assert calls["port"] == 8000
    assert calls["thread_target"] is main._open_browser_when_ready
    assert calls["daemon"] is True
    assert len(started) == 1


def test_open_browser_waits_for_server(monkeypatch: pytest.MonkeyPatch) -> None:
    states = iter([False, True])
    opened: list[str] = []
    monkeypatch.setattr(main, "_server_is_up", lambda: next(states))
    monkeypatch.setattr("time.sleep", lambda _: None)
    monkeypatch.setattr("webbrowser.open", opened.append)
    main._open_browser_when_ready()
    assert opened == ["http://127.0.0.1:8000"]


def test_open_browser_gives_up_after_deadline(monkeypatch: pytest.MonkeyPatch) -> None:
    opened: list[str] = []
    monkeypatch.setattr(main, "BROWSER_WAIT_SECONDS", 0.0)
    monkeypatch.setattr("webbrowser.open", opened.append)
    main._open_browser_when_ready()
    assert opened == []


def test_server_is_up_detects_listening_socket(monkeypatch: pytest.MonkeyPatch) -> None:
    with socket.socket() as server:
        server.bind(("127.0.0.1", 0))
        server.listen()
        monkeypatch.setattr(main, "PORT", server.getsockname()[1])
        assert main._server_is_up() is True
    assert main._server_is_up() is False
