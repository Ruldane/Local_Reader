from uuid import UUID

from fastapi import APIRouter

from reader.domain.highlights import check_note
from reader.use_cases.keep_highlight import keep_highlight
from reader.web.dependencies import ReadingDep, StoresDep
from reader.web.schemas import HighlightChange, HighlightIn, HighlightOut

router = APIRouter(tags=["highlights"])


@router.get("/books/{book_id}/highlights")
def list_highlights(book_id: UUID, stores: ReadingDep) -> list[HighlightOut]:
    return [HighlightOut.of(h) for h in stores.highlights.of_book(book_id)]


@router.post("/books/{book_id}/highlights", status_code=201)
def add_highlight(book_id: UUID, body: HighlightIn, stores: StoresDep) -> HighlightOut:
    return HighlightOut.of(
        keep_highlight(stores, book_id, body.span.to_domain(), body.color, body.note)
    )


@router.patch("/highlights/{highlight_id}")
def change_highlight(highlight_id: UUID, body: HighlightChange, stores: StoresDep) -> HighlightOut:
    return HighlightOut.of(
        stores.highlights.change(highlight_id, body.color, check_note(body.note))
    )


@router.delete("/highlights/{highlight_id}", status_code=204)
def remove_highlight(highlight_id: UUID, stores: StoresDep) -> None:
    stores.highlights.remove(highlight_id)
