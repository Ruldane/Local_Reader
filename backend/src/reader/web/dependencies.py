"""What routes can ask for."""

from collections.abc import Iterator
from dataclasses import dataclass
from typing import Annotated, cast

from fastapi import Depends, Request

from reader.adapters.engine import Engine
from reader.adapters.file_store import FileStore
from reader.adapters.postgres import Stores
from reader.adapters.postgres.connection import Pool, transaction


@dataclass(frozen=True)
class Services:
    pool: Pool
    files: FileStore
    largest_upload: int
    engine: Engine


def services(request: Request) -> Services:
    return cast(Services, request.app.state.services)


def stores(found: Annotated[Services, Depends(services)]) -> Iterator[Stores]:
    with transaction(found.pool) as opened:
        yield opened


ServicesDep = Annotated[Services, Depends(services)]
# "function" scope commits before the reply is sent, so the client can read its own write.
StoresDep = Annotated[Stores, Depends(stores, scope="function")]
