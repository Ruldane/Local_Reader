from uuid import UUID

from fastapi import APIRouter

from reader.web.dependencies import ReadingDep, StoresDep
from reader.web.schemas import ShelfIn, ShelfName, ShelfOut

router = APIRouter(prefix="/shelves", tags=["shelves"])


@router.get("")
def list_shelves(stores: ReadingDep) -> list[ShelfOut]:
    return [ShelfOut.model_validate(shelf) for shelf in stores.shelves.all()]


@router.post("", status_code=201)
def add_shelf(body: ShelfIn, stores: StoresDep) -> ShelfOut:
    return ShelfOut.model_validate(stores.shelves.add(body.name, body.space))


@router.patch("/{shelf_id}", status_code=204)
def rename_shelf(shelf_id: UUID, body: ShelfName, stores: StoresDep) -> None:
    stores.shelves.rename(shelf_id, body.name)


@router.delete("/{shelf_id}", status_code=204)
def remove_shelf(shelf_id: UUID, stores: StoresDep) -> None:
    """The books stay in the library."""
    stores.shelves.remove(shelf_id)


@router.put("/{shelf_id}/books/{book_id}", status_code=204)
def place_book(shelf_id: UUID, book_id: UUID, stores: StoresDep) -> None:
    stores.shelves.place(shelf_id, book_id)


@router.delete("/{shelf_id}/books/{book_id}", status_code=204)
def take_book_off(shelf_id: UUID, book_id: UUID, stores: StoresDep) -> None:
    stores.shelves.take_off(shelf_id, book_id)
