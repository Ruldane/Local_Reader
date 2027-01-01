"""Adding a book that is in Google Drive, without downloading it by hand."""

from typing import Annotated

from fastapi import APIRouter
from fastapi import Path as InPath

from reader.domain.errors import DriveUnavailable
from reader.web.dependencies import ServicesDep
from reader.web.schemas import BookOut, DriveFileOut, DriveOut, SpaceIn
from reader.web.uploads import add_to_library

router = APIRouter(prefix="/drive", tags=["drive"])

FileId = Annotated[str, InPath(pattern="^[0-9a-f]{32}$")]


@router.post("/look", status_code=202)
def look(services: ServicesDep) -> DriveOut:
    """Search the folders of Google Drive on this PC. Nothing is sent and no file is opened."""
    services.drive.look()
    return found(services)


@router.get("")
def found(services: ServicesDep) -> DriveOut:
    return DriveOut(
        is_here=bool(services.drive.places()),
        is_looking=services.drive.is_looking,
        files=[DriveFileOut.of(file) for file in services.drive.files()],
    )


@router.post("/files/{file_id}/book", status_code=201)
def add_from_drive(file_id: FileId, body: SpaceIn, services: ServicesDep) -> BookOut:
    """Drive brings the file, and the library keeps a copy. The one in Drive is not changed."""
    file = services.drive.file(file_id)
    try:
        content = file.path.open("rb")
    except OSError as error:
        raise DriveUnavailable(_NO_ANSWER) from error
    with content:
        return add_to_library(content, file.path.name, body.space, services, _NO_ANSWER)


_NO_ANSWER = (
    "Google Drive did not give this file. Check that Google Drive is running and that this PC is "
    "online, then try again."
)
