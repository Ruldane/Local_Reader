from fastapi import APIRouter

from reader.web.dependencies import ReadingDep
from reader.web.schemas import Health

router = APIRouter(tags=["health"])


@router.get("/health")
def health(stores: ReadingDep) -> Health:
    return Health(status="ready", books=stores.books.count())
