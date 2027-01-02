"""What routes can ask for."""

from collections.abc import Callable, Iterator
from dataclasses import dataclass
from typing import Annotated, cast
from uuid import UUID

from fastapi import Depends, Request

from reader.adapters.drive import Drive
from reader.adapters.engine import Engine
from reader.adapters.file_store import FileStore
from reader.adapters.online import Keys
from reader.adapters.sqlite import Stores
from reader.adapters.sqlite.database import Database
from reader.web.agent_desk import AgentDesk


@dataclass(frozen=True)
class Services:
    database: Database
    files: FileStore
    largest_upload: int
    engine: Engine
    drive: Drive
    keys: Keys
    desk: AgentDesk
    write_later: Callable[[UUID], None]  # has an online model answer a request, in its turn
    learn_later: Callable[[], None]  # finds how chapters nest in books that do not say it yet


def services(request: Request) -> Services:
    return cast(Services, request.app.state.services)


def stores(found: Annotated[Services, Depends(services)]) -> Iterator[Stores]:
    with found.database.transaction() as opened:
        yield opened


def stores_to_read(found: Annotated[Services, Depends(services)]) -> Iterator[Stores]:
    with found.database.reading() as opened:
        yield opened


ServicesDep = Annotated[Services, Depends(services)]
# "function" scope commits before the reply is sent, so the client can read its own write.
StoresDep = Annotated[Stores, Depends(stores, scope="function")]
# For routes that change nothing. They never wait for one that does.
ReadingDep = Annotated[Stores, Depends(stores_to_read, scope="function")]
