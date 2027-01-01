"""Composition root: build the real adapters, connect them, and hand back the application."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from reader.adapters.engine import Engine
from reader.adapters.file_store import FileStore
from reader.adapters.postgres.connection import migrate, open_pool
from reader.settings import Settings
from reader.web.app import build_app
from reader.web.dependencies import Services


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or Settings.from_environment()

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        migrate(settings.database_url, settings.migrations)
        pool = open_pool(settings.database_url)
        app.state.services = Services(
            pool,
            FileStore(settings.library),
            settings.largest_upload,
            Engine(settings.engine_url),
        )
        try:
            yield
        finally:
            pool.close()

    return build_app(lifespan, settings.allowed_hosts, settings.site)
