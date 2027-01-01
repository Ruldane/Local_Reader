"""Put the whole library in one file, and bring it back."""

from collections.abc import Callable, Iterable, Iterator
from contextlib import AbstractContextManager
from datetime import UTC, datetime
from typing import BinaryIO, Protocol
from uuid import UUID

from reader.domain.backup import (
    SECTIONS,
    VERSION,
    Entry,
    Manifest,
    Merge,
    RestoreReport,
    UnreadableBackup,
    check_manifest,
    sections_in,
)

type FileEntry = tuple[str, BinaryIO]  # a name inside the folder of the book, and its content


class Records(Protocol):
    def freeze(self) -> None: ...
    def lines(self, section: str) -> Iterator[str]: ...
    def add(self, section: str, entries: Iterable[Entry]) -> None: ...
    def book_digests(self) -> dict[str, str]: ...
    def shelf_names(self) -> dict[str, str]: ...


class RecordsTransaction(Protocol):
    @property
    def backup(self) -> Records: ...


class Files(Protocol):
    def stored(self, book_id: UUID) -> Iterator[FileEntry]: ...
    def restore(self, book_id: UUID, entries: Iterable[FileEntry]) -> None: ...
    def digest(self, book_id: UUID, book_format: str) -> str: ...
    def forget(self, book_id: UUID) -> None: ...


class ArchiveWriter(Protocol):
    def write_manifest(self, manifest: Manifest) -> None: ...
    def write_section(self, section: str, lines: Iterable[str]) -> None: ...
    def write_file(self, book_id: UUID, entry: FileEntry) -> None: ...


class ArchiveReader(Protocol):
    def manifest(self) -> Manifest: ...
    def section(self, section: str) -> Iterator[Entry]: ...
    def files(self, book_id: UUID) -> Iterator[FileEntry]: ...


type Transaction = Callable[[], AbstractContextManager[RecordsTransaction]]


def back_up(archive: ArchiveWriter, files: Files, transaction: Transaction) -> None:
    with transaction() as library:
        library.backup.freeze()  # every section shows the same instant
        book_ids = [UUID(book_id) for book_id in library.backup.book_digests()]
        archive.write_manifest(Manifest(VERSION, datetime.now(UTC), len(book_ids)))
        for section in SECTIONS:
            archive.write_section(section, library.backup.lines(section))
        for book_id in book_ids:
            for entry in files.stored(book_id):
                archive.write_file(book_id, entry)


def restore(archive: ArchiveReader, files: Files, transaction: Transaction) -> RestoreReport:
    """Everything is added, or nothing is."""
    manifest = archive.manifest()
    check_manifest(manifest)
    restored: list[UUID] = []
    try:
        with transaction() as library:
            known = library.backup.book_digests()
            merge = Merge(set(known), set(known.values()), library.backup.shelf_names())
            for section in sections_in(manifest):
                taken = (merge.take(section, entry) for entry in archive.section(section))
                library.backup.add(section, (entry for entry in taken if entry is not None))
            for book in merge.added_books:
                book_id = UUID(book["id"])
                restored.append(book_id)
                files.restore(book_id, archive.files(book_id))
                if files.digest(book_id, book["format"]) != book["file_digest"]:
                    raise UnreadableBackup(f"This backup is damaged: {book['title']} is changed.")
    except BaseException as error:
        for book_id in restored:
            files.forget(book_id)
        if isinstance(error, KeyError | ValueError | TypeError):
            raise UnreadableBackup("This backup is damaged: a part of it is unreadable.") from error
        raise
    return RestoreReport(len(merge.added_books), merge.already_there)
