"""All SQL lives here, one store per subject. Stores never commit: the caller owns that."""

import sqlite3
from dataclasses import dataclass

from reader.adapters.sqlite.backup import BackupStore
from reader.adapters.sqlite.books import BookStore
from reader.adapters.sqlite.highlights import HighlightStore
from reader.adapters.sqlite.options import OptionStore
from reader.adapters.sqlite.preferences import PreferenceStore
from reader.adapters.sqlite.progress import ProgressStore
from reader.adapters.sqlite.requests import RequestStore
from reader.adapters.sqlite.search import SearchStore
from reader.adapters.sqlite.sessions import SessionStore
from reader.adapters.sqlite.shelves import ShelfStore
from reader.adapters.sqlite.translations import TranslationStore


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
    def on(cls, connection: sqlite3.Connection) -> "Stores":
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
