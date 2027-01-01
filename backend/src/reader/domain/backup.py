"""What a backup holds, and which parts of it a library still needs.

Restoring only adds. A book that is already in the library stays exactly as it is, so a
restore can never cost a highlight or a note made since.
"""

from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

from reader.domain.errors import ReaderError

VERSION = 3  # 2 added translations, 3 added Word, Markdown and HTML files

# In this order, because each part refers to the ones before it.
SECTIONS = (
    "books",
    "chapters",
    "blocks",
    "shelves",
    "shelf_books",
    "progress",
    "highlights",
    "preferences",
    "sessions",
    "passages_read",
    "notes",
    "translations",
)
_ADDED_IN = {"translations": 2}

type Entry = Mapping[str, Any]


class UnreadableBackup(ReaderError):
    """The file is not a backup, is damaged, or comes from a newer version."""


@dataclass(frozen=True)
class Manifest:
    version: int
    created_at: datetime
    books: int


@dataclass(frozen=True)
class RestoreReport:
    added: int
    already_there: int


def shelf_key(shelf: Mapping[str, Any]) -> str:
    """Two shelves with the same key are the same shelf. Old backups only knew books."""
    return f"{shelf.get('space', 'books')}/{shelf['name'].lower()}"


def check_manifest(manifest: Manifest) -> None:
    if manifest.version > VERSION:
        raise UnreadableBackup(
            "This backup was made by a newer version of Local Reader. Update it, then try again."
        )


def sections_in(manifest: Manifest) -> list[str]:
    """A backup made before a section existed is still complete."""
    return [name for name in SECTIONS if _ADDED_IN.get(name, 1) <= manifest.version]


@dataclass
class Merge:
    """Decides, entry by entry, what is missing from the library."""

    book_ids: set[str]
    digests: set[str]
    shelves: dict[str, str]  # by `shelf_key`
    added_books: list[Entry] = field(default_factory=list)
    already_there: int = 0
    _new_books: set[str] = field(default_factory=set)
    _new_shelves: set[str] = field(default_factory=set)
    _new_sessions: set[str] = field(default_factory=set)
    _shelf_ids: dict[str, str] = field(default_factory=dict)  # in the backup to in the library

    def take(self, section: str, entry: Entry) -> Entry | None:
        """Return the entry to add, or None when the library does not need it."""
        match section:
            case "books":
                return self._book(entry)
            case "shelves":
                return self._shelf(entry)
            case "shelf_books":
                shelf = self._shelf_ids.get(entry["shelf_id"])
                is_new = entry["book_id"] in self._new_books
                return {**entry, "shelf_id": shelf} if shelf and is_new else None
            case "preferences":
                return entry if self._needs_preferences(entry) else None
            case "sessions":
                if entry["book_id"] not in self._new_books:
                    return None
                self._new_sessions.add(entry["id"])
                return entry
            case "passages_read":
                return entry if entry["session_id"] in self._new_sessions else None
            case _:
                return entry if entry["book_id"] in self._new_books else None

    def _book(self, entry: Entry) -> Entry | None:
        if entry["id"] in self.book_ids or entry["file_digest"] in self.digests:
            self.already_there += 1
            return None
        self._new_books.add(entry["id"])
        self.added_books.append(entry)
        return entry

    def _shelf(self, entry: Entry) -> Entry | None:
        """A shelf with the same name is the same shelf."""
        known = self.shelves.get(shelf_key(entry))
        if known is None and entry["id"] in self.shelves.values():
            known = entry["id"]  # renamed since the backup
        self._shelf_ids[entry["id"]] = known or entry["id"]
        if known:
            return None
        self._new_shelves.add(entry["id"])
        return entry

    def _needs_preferences(self, entry: Entry) -> bool:
        match entry["scope"]:
            case "book":
                return entry["book_id"] in self._new_books
            case "shelf":
                return entry["shelf_id"] in self._new_shelves
            case _:
                return True  # kept only when the library has no choice of its own yet
