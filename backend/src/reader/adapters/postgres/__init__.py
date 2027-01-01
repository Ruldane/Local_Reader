"""All SQL lives here, one store per subject. Stores never commit: the caller owns that."""

from dataclasses import dataclass

from psycopg import Connection

from reader.adapters.postgres.backup import BackupStore
from reader.adapters.postgres.books import BookStore
from reader.adapters.postgres.highlights import HighlightStore
from reader.adapters.postgres.options import OptionStore
from reader.adapters.postgres.preferences import PreferenceStore
from reader.adapters.postgres.progress import ProgressStore
from reader.adapters.postgres.requests import RequestStore
from reader.adapters.postgres.rows import DictRow
from reader.adapters.postgres.search import SearchStore
from reader.adapters.postgres.sessions import SessionStore
from reader.adapters.postgres.shelves import ShelfStore
from reader.adapters.postgres.translations import TranslationStore


@dataclass(frozen=True)
class Stores:
    """Every store, sharing one transaction."""

    books: BookStore
    shelves: ShelfStore
    progress: ProgressStore
    highlights: HighlightStore
    preferences: PreferenceStore
    sessions: SessionStore
    search: SearchStore
    backup: BackupStore
    translations: TranslationStore
    requests: RequestStore
    options: OptionStore

    @classmethod
    def on(cls, connection: Connection[DictRow]) -> "Stores":
        return cls(
            BookStore(connection),
            ShelfStore(connection),
            ProgressStore(connection),
            HighlightStore(connection),
            PreferenceStore(connection),
            SessionStore(connection),
            SearchStore(connection),
            BackupStore(connection),
            TranslationStore(connection),
            RequestStore(connection),
            OptionStore(connection),
        )
