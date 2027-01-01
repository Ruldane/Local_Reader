"""The HTTP application: routes, error replies and local only protection."""

import mimetypes
from collections.abc import Callable
from contextlib import AbstractAsyncContextManager
from pathlib import Path
from urllib.parse import urlsplit

from fastapi import FastAPI, Request, Response
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.middleware.base import RequestResponseEndpoint
from starlette.routing import Route

from reader.domain.backup import UnreadableBackup
from reader.domain.errors import (
    DriveUnavailable,
    EngineUnavailable,
    InvalidRequest,
    LibraryNotWritable,
    NotFound,
    ReaderError,
    UnsupportedBook,
    WritingFailed,
)
from reader.domain.progress import StaleProgress
from reader.web.agent_tools import AgentDoor
from reader.web.routes import (
    backup,
    books,
    drive,
    engine,
    health,
    highlights,
    options,
    preferences,
    progress,
    search,
    sessions,
    shelves,
    writing,
)
from reader.web.schemas import ProgressOut

_STATUS = {
    NotFound: 404,
    InvalidRequest: 422,
    UnsupportedBook: 415,
    UnreadableBackup: 415,
    LibraryNotWritable: 507,
    EngineUnavailable: 503,
    DriveUnavailable: 503,
    WritingFailed: 502,
}
# Windows lets any installed program change what these mean, and browsers then refuse the files.
_FILE_TYPES = {
    ".css": "text/css",
    ".js": "text/javascript",
    ".mjs": "text/javascript",
    ".svg": "image/svg+xml",
    ".wasm": "application/wasm",
    ".woff2": "font/woff2",
}
_PAGE_POLICY = (
    "default-src 'self'; img-src 'self' blob: data:; media-src 'self' blob:; "
    "style-src 'self' 'unsafe-inline'; "
    "font-src 'self' data:; worker-src 'self' blob:; script-src 'self' 'wasm-unsafe-eval'; "
    "object-src 'none'; base-uri 'none'; frame-ancestors 'none'"
)


def build_app(
    lifespan: Callable[[FastAPI], AbstractAsyncContextManager[None]],
    allowed_hosts: tuple[str, ...],
    site: Path | None,
    agents: AgentDoor,
) -> FastAPI:
    app = FastAPI(title="Local Reader", lifespan=lifespan)
    for resource in (
        health, books, drive, progress, highlights, sessions, shelves, preferences, search, backup,
        engine, options, writing,
    ):  # fmt: skip
        app.include_router(resource.router, prefix="/api")

    @app.exception_handler(StaleProgress)
    def stale_progress(_: Request, error: StaleProgress) -> JSONResponse:
        current = ProgressOut.of(error.current).model_dump() if error.current else None
        return JSONResponse({"detail": str(error), "current": current}, status_code=409)

    @app.exception_handler(ReaderError)
    def reader_error(_: Request, error: ReaderError) -> JSONResponse:
        return JSONResponse({"detail": str(error)}, status_code=_STATUS.get(type(error), 400))

    @app.middleware("http")
    async def stay_local(request: Request, call_next: RequestResponseEndpoint) -> Response:
        """Refuse other websites: a page on the internet must not reach this library."""
        origin = request.headers.get("origin")
        hosts = [request.url.hostname, urlsplit(origin).hostname if origin else None]
        if hosts[0] not in allowed_hosts or (origin and hosts[1] not in allowed_hosts):
            return JSONResponse({"detail": "Local Reader only answers this PC."}, status_code=403)
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["Content-Security-Policy"] = _PAGE_POLICY
        return response

    app.router.routes.append(Route("/mcp", agents, include_in_schema=False))
    if site:
        _serve_site(app, site)
    return app


def _serve_site(app: FastAPI, site: Path) -> None:
    for ending, kind in _FILE_TYPES.items():
        mimetypes.add_type(kind, ending)
    app.mount("/assets", StaticFiles(directory=site / "assets"))

    @app.get("/{path:path}", include_in_schema=False)
    def page(path: str) -> Response:
        """Every address outside the API shows the interface, which has its own routes."""
        if path.startswith("api/"):
            return JSONResponse({"detail": "Unknown address."}, status_code=404)
        file = (site / path).resolve()
        if path and file.is_relative_to(site.resolve()) and file.is_file():
            return FileResponse(file)
        return FileResponse(site / "index.html", headers={"Cache-Control": "no-cache"})
