"""Composition root: build the real adapters, connect them, and hand back the application."""

from collections.abc import AsyncIterator
from concurrent.futures import ThreadPoolExecutor
from contextlib import AbstractContextManager, asynccontextmanager
from uuid import UUID

from fastapi import FastAPI

from reader.adapters.documents import parse_book
from reader.adapters.drive import Drive
from reader.adapters.engine import Engine
from reader.adapters.file_store import FileStore
from reader.adapters.online import Models
from reader.adapters.sqlite import Stores
from reader.adapters.sqlite.database import Database
from reader.domain.writers import WRITERS, Service
from reader.settings import Settings
from reader.use_cases.learn_levels import learn_levels
from reader.use_cases.write_online import OnlineModels, write_online
from reader.web.agent_desk import AgentDesk
from reader.web.agent_tools import AgentDoor, build_agent_server
from reader.web.app import build_app
from reader.web.dependencies import Services


def create_app(settings: Settings | None = None, models: OnlineModels | None = None) -> FastAPI:
    settings = settings or Settings.from_environment()
    writers = models or Models(settings.keys)

    def use_library() -> AbstractContextManager[Stores]:
        database: Database = app.state.services.database
        return database.transaction()

    agents = build_agent_server(use_library)

    def agents_are_chosen() -> bool:
        with use_library() as stores:
            chosen = stores.options.read()
        ids = (chosen.translate_with, chosen.summarize_with)
        return any(WRITERS[writer].service is Service.AGENT for writer in ids if writer in WRITERS)

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        database = Database(settings.library / "reader.db")
        with database.transaction() as stores:
            stores.requests.close_interrupted([w.id for w in WRITERS.values() if w.is_online])
        # One at a time: the reader can stop a long list of chapters between two of them.
        queue = ThreadPoolExecutor(1, thread_name_prefix="writer")

        def write_later(request_id: UUID) -> None:
            queue.submit(write_online, request_id, use_library, writers)

        files = FileStore(settings.library)

        def learn_later() -> None:
            queue.submit(learn_levels, database.transaction, files, parse_book)

        app.state.services = Services(
            database,
            files,
            settings.largest_upload,
            Engine(settings.engine_url, settings.engine_key),
            Drive(settings.drives),
            settings.keys,
            AgentDesk(),
            write_later,
            learn_later,
        )
        learn_later()
        try:
            async with agents.session_manager.run():
                yield
        finally:
            queue.shutdown(wait=False, cancel_futures=True)
            database.close()

    door = AgentDoor(agents, agents_are_chosen, list(settings.allowed_hosts))
    app = build_app(lifespan, settings.allowed_hosts, settings.site, door)
    return app
