from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Query

from reader.domain.library import Space
from reader.web.dependencies import ReadingDep
from reader.web.schemas import SearchHitOut

router = APIRouter(tags=["search"])


@router.get("/search")
def search(
    q: Annotated[str, Query(min_length=2, max_length=200)],
    stores: ReadingDep,
    book: UUID | None = None,
    space: Space | None = None,
) -> list[SearchHitOut]:
    hits = stores.search.find(q, book, space, limit=100 if book else 40)
    return [SearchHitOut.model_validate(hit) for hit in hits]
