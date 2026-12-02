import socket
import threading
import time
import webbrowser
from pathlib import Path

import uvicorn
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from conversa_imagens.api.routes import router as api_router

STATIC_DIR = Path(__file__).parent / "static"
INDEX_FILE = STATIC_DIR / "index.html"
HOST = "127.0.0.1"
PORT = 8000
APP_URL = f"http://{HOST}:{PORT}"
BROWSER_WAIT_SECONDS = 15.0


def create_app() -> FastAPI:
    app = FastAPI(title="Conversa Imagens", version="0.1.0")
    app.include_router(api_router)
    app.mount(
        "/static",
        StaticFiles(directory=STATIC_DIR, check_dir=False),
        name="static",
    )

    @app.get("/", include_in_schema=False)
    def index() -> FileResponse:
        if not INDEX_FILE.is_file():
            raise HTTPException(status_code=404, detail="Interface não encontrada.")
        return FileResponse(INDEX_FILE)

    return app


app = create_app()


def _server_is_up() -> bool:
    try:
        with socket.create_connection((HOST, PORT), timeout=0.5):
            return True
    except OSError:
        return False


def _open_browser_when_ready() -> None:
    deadline = time.monotonic() + BROWSER_WAIT_SECONDS
    while time.monotonic() < deadline:
        if _server_is_up():
            webbrowser.open(APP_URL)
            return
        time.sleep(0.3)


def run() -> None:
    threading.Thread(target=_open_browser_when_ready, daemon=True).start()
    uvicorn.run(app, host=HOST, port=PORT)
