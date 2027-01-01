from uuid import UUID

from fastapi import APIRouter

from reader.domain.progress import CursorKind, ProgressWrite
from reader.use_cases.move_bookmark import move_bookmark
from reader.web.dependencies import StoresDep
from reader.web.schemas import ProgressIn, ProgressOut

router = APIRouter(tags=["progress"])


@router.put("/books/{book_id}/progress/{kind}")
def save_progress(
    book_id: UUID, kind: CursorKind, body: ProgressIn, stores: StoresDep
) -> ProgressOut:
    """Move one bookmark. A 409 reply carries the place saved by the other window."""
    write = ProgressWrite(body.anchor.to_domain(), body.event_id, body.expected_revision)
    return ProgressOut.of(move_bookmark(stores, book_id, kind, write))
