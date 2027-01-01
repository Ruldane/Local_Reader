import tempfile
from datetime import date
from pathlib import Path

from fastapi import APIRouter, UploadFile
from fastapi.responses import FileResponse
from starlette.background import BackgroundTask

from reader.adapters.backup_archive import ArchiveReader, ArchiveWriter
from reader.adapters.postgres.connection import transaction
from reader.use_cases.back_up_library import back_up, restore
from reader.web.dependencies import ServicesDep
from reader.web.schemas import RestoreOut

router = APIRouter(prefix="/backup", tags=["backup"])


@router.get("")
def download_backup(services: ServicesDep) -> FileResponse:
    with tempfile.NamedTemporaryFile(suffix=".zip", delete=False) as made:
        target = Path(made.name)
    try:
        with ArchiveWriter(target) as archive:
            back_up(archive, services.files, lambda: transaction(services.pool))
    except BaseException:
        target.unlink()
        raise
    return FileResponse(
        target,
        media_type="application/zip",
        filename=f"Local Reader {date.today().isoformat()}.zip",
        background=BackgroundTask(target.unlink),
    )


@router.post("/restore")
def restore_backup(file: UploadFile, services: ServicesDep) -> RestoreOut:
    archive = ArchiveReader(file.file)
    report = restore(archive, services.files, lambda: transaction(services.pool))
    return RestoreOut.model_validate(report)
