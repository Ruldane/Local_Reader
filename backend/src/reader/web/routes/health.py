from fastapi import APIRouter

from reader.web.dependencies import StoresDep
from reader.web.schemas import Health

router = APIRouter(tags=["health"])


@router.get("/health")
def health(stores: StoresDep) -> Health:
    return Health(status="ready", books=stores.books.count())
