from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Form, UploadFile
from fastapi.responses import FileResponse

from reader.domain.books import BookFormat
from reader.domain.errors import NotFound
from reader.domain.library import Space
from reader.domain.progress import CursorKind
from reader.web.dependencies import ReadingDep, ServicesDep, StoresDep
from reader.web.schemas import (
    BlockOut,
    BookChange,
    BookDetailsOut,
    BookmarksOut,
    BookOnPileOut,
    BookOut,
    ChapterOut,
    ProgressOut,
    SpaceIn,
    WordRangeOut,
)
from reader.web.uploads import add_to_library

router = APIRouter(prefix="/books", tags=["books"])

_FOREVER = {"Cache-Control": "private, max-age=31536000, immutable"}


@router.get("")
def list_books(stores: ReadingDep) -> list[BookOnPileOut]:
    bookmarks = stores.progress.word_positions()
    coverage = stores.sessions.coverage()
    openings = stores.books.openings()
    return [
        BookOnPileOut.of(
            book,
            bookmarks.get((book.id, CursorKind.VISUAL)),
            bookmarks.get((book.id, CursorKind.AUDIO)),
            [WordRangeOut.model_validate(part) for part in coverage.get(book.id, [])],
            openings.get(book.id, ""),
        )
        for book in stores.books.all()
    ]


@router.post("", status_code=201)
def add_book(
    file: UploadFile,
    services: ServicesDep,
    space: Annotated[Space, Form()] = Space.BOOKS,
) -> BookOut:
    """A file already in the library stays where it is. The reply says in which space."""
    return add_to_library(file.file, file.filename or "", space, services)


@router.get("/{book_id}")
def open_book(book_id: UUID, stores: StoresDep) -> BookDetailsOut:
    stores.books.mark_opened(book_id)
    bookmarks = stores.progress.of_book(book_id)
    return BookDetailsOut(
        book=BookOut.model_validate(stores.books.get(book_id)),
        chapters=[ChapterOut.model_validate(c) for c in stores.books.chapters(book_id)],
        page_starts=stores.books.page_starts(book_id),
        bookmarks=BookmarksOut(
            **{kind.value: ProgressOut.of(progress) for kind, progress in bookmarks.items()}
        ),
    )


@router.patch("/{book_id}")
def change_book(book_id: UUID, change: BookChange, stores: StoresDep) -> BookOut:
    stores.books.rename(book_id, change.title, change.author)
    return BookOut.model_validate(stores.books.get(book_id))


@router.put("/{book_id}/space")
def move_book(book_id: UUID, body: SpaceIn, stores: StoresDep) -> BookOut:
    stores.books.move(book_id, body.space)
    return BookOut.model_validate(stores.books.get(book_id))


@router.delete("/{book_id}", status_code=204)
def remove_book(book_id: UUID, services: ServicesDep) -> None:
    with services.database.transaction() as stores:
        stores.books.remove(book_id)
    services.files.forget(book_id)


@router.get("/{book_id}/chapters/{number}")
def read_chapter(book_id: UUID, number: int, stores: ReadingDep) -> list[BlockOut]:
    chapter = next((c for c in stores.books.chapters(book_id) if c.number == number), None)
    if chapter is None:
        raise NotFound("This chapter does not exist.")
    blocks = stores.books.blocks(book_id, chapter.first_block, chapter.last_block)
    return [BlockOut.of(block) for block in blocks]


@router.get("/{book_id}/file")
def original_file(book_id: UUID, stores: ReadingDep, services: ServicesDep) -> FileResponse:
    book_format = stores.books.get(book_id).format
    path = services.files.book_file(book_id, book_format)
    if book_format == BookFormat.PDF:
        return FileResponse(path, media_type="application/pdf")
    # Never shown by the browser: an HTML file opened here could act as Local Reader.
    return FileResponse(path, media_type="application/octet-stream", filename=path.name)


@router.get("/{book_id}/images/{name}")
def image(book_id: UUID, name: str, services: ServicesDep) -> FileResponse:
    return FileResponse(services.files.image(book_id, name), headers=_FOREVER)
