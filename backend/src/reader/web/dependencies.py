"""What routes can ask for."""

from collections.abc import Callable, Iterator
from contextlib import AbstractContextManager
from dataclasses import dataclass
from typing import Annotated, cast
from uuid import UUID

from fastapi import Depends, Request

from reader.adapters.engine import Engine
from reader.adapters.file_store import FileStore
from reader.adapters.online import Keys
from reader.adapters.postgres import Stores
from reader.adapters.postgres.connection import Pool, transaction
from reader.web.agent_desk import AgentDesk


@dataclass(frozen=True)
class Services:
    pool: Pool
    files: FileStore
    largest_upload: int
    engine: Engine
    keys: Keys
    desk: AgentDesk
    write_later: Callable[[UUID], None]  # has an online model answer a request, in its turn


def services(request: Request) -> Services:
    return cast(Services, request.app.state.services)


def transaction_of(found: Services) -> AbstractContextManager[Stores]:
    """For routes that must commit before they hand the work to someone else."""
    return transaction(found.pool)


def stores(found: Annotated[Services, Depends(services)]) -> Iterator[Stores]:
    with transaction(found.pool) as opened:
        yield opened


ServicesDep = Annotated[Services, Depends(services)]
# "function" scope commits before the reply is sent, so the client can read its own write.
StoresDep = Annotated[Stores, Depends(stores, scope="function")]
