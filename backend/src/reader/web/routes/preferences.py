from uuid import UUID

from fastapi import APIRouter

from reader.domain.preferences import Layer, Scope, check_values, resolve
from reader.web.dependencies import ReadingDep, StoresDep
from reader.web.schemas import PreferencesOut, PreferenceValues

router = APIRouter(tags=["preferences"])


@router.get("/preferences")
def everywhere(stores: ReadingDep) -> PreferencesOut:
    layer = Layer(Scope.EVERYWHERE, stores.preferences.chosen(Scope.EVERYWHERE))
    return PreferencesOut.model_validate(resolve([layer]))


@router.get("/books/{book_id}/preferences")
def for_book(book_id: UUID, stores: ReadingDep) -> PreferencesOut:
    """The choices that apply to this book, and the scope each one comes from."""
    layers = stores.preferences.layers_for_book(book_id)
    return PreferencesOut.model_validate(resolve(layers))


@router.patch("/preferences", status_code=204)
def change_everywhere(body: PreferenceValues, stores: StoresDep) -> None:
    _change(stores, body, Scope.EVERYWHERE)


@router.patch("/shelves/{shelf_id}/preferences", status_code=204)
def change_for_shelf(shelf_id: UUID, body: PreferenceValues, stores: StoresDep) -> None:
    _change(stores, body, Scope.SHELF, shelf_id=shelf_id)


@router.patch("/books/{book_id}/preferences", status_code=204)
def change_for_book(book_id: UUID, body: PreferenceValues, stores: StoresDep) -> None:
    _change(stores, body, Scope.BOOK, book_id=book_id)


def _change(
    stores: StoresDep,
    body: PreferenceValues,
    scope: Scope,
    shelf_id: UUID | None = None,
    book_id: UUID | None = None,
) -> None:
    """Sent values are chosen, values sent as null go back to being inherited."""
    sent = body.model_dump(exclude_unset=True)
    chosen = stores.preferences.chosen(scope, shelf_id, book_id)
    kept = {name: value for name, value in {**chosen, **sent}.items() if value is not None}
    stores.preferences.choose(scope, check_values(kept), shelf_id, book_id)
