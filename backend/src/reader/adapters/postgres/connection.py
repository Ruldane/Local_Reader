"""Opening PostgreSQL and bringing its schema up to date."""

from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

from alembic import command
from alembic.config import Config
from psycopg import Connection
from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool
from sqlalchemy import create_engine, text

from reader.adapters.postgres import Stores
from reader.adapters.postgres.rows import DictRow

_MIGRATION_LOCK = 4_400_001

type Pool = ConnectionPool[Connection[DictRow]]


def open_pool(url: str) -> Pool:
    return ConnectionPool(
        url,
        connection_class=Connection[DictRow],
        kwargs={"row_factory": dict_row},
        min_size=1,
        max_size=8,
        open=True,
    )


@contextmanager
def transaction(pool: Pool) -> Iterator[Stores]:
    """Commit when the block ends, roll back when it raises."""
    with pool.connection() as connection:
        yield Stores.on(connection)


def migrate(url: str, migrations: Path) -> None:
    """Apply pending migrations. The lock keeps two starting servers from colliding."""
    config = Config()
    config.set_main_option("script_location", str(migrations))
    engine = create_engine(url.replace("postgresql://", "postgresql+psycopg://", 1))
    with engine.connect() as connection:
        connection.execute(text("SELECT pg_advisory_lock(:key)"), {"key": _MIGRATION_LOCK})
        connection.commit()
        try:
            config.attributes["connection"] = connection
            command.upgrade(config, "head")
            connection.commit()
        finally:
            connection.rollback()
            connection.execute(text("SELECT pg_advisory_unlock(:key)"), {"key": _MIGRATION_LOCK})
            connection.commit()
    engine.dispose()
