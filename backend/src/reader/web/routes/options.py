from fastapi import APIRouter

from reader.adapters.sqlite.options import Options
from reader.domain.errors import InvalidRequest
from reader.domain.writers import (
    LOCAL,
    WRITERS,
    Service,
    Writer,
    find_writer,
    summary_estimate,
    translation_price,
)
from reader.web.dependencies import ReadingDep, Services, ServicesDep, StoresDep
from reader.web.schemas_writing import OptionsIn, OptionsOut, WriterOut

_TWENTY_PAGES = 36_000  # characters

router = APIRouter(prefix="/options", tags=["options"])


@router.get("")
def read(stores: ReadingDep, services: ServicesDep) -> OptionsOut:
    chosen = stores.options.read()
    return OptionsOut(
        translate_with=chosen.translate_with,
        summarize_with=chosen.summarize_with,
        writers=[_describe(writer, services) for writer in WRITERS.values()],
        helper_is_running=services.desk.is_open,
    )


@router.put("")
def choose(body: OptionsIn, stores: StoresDep, services: ServicesDep) -> OptionsOut:
    """Choosing sends nothing. Each summary and each chapter is asked for on its own."""
    for writer_id in (body.translate_with, body.summarize_with):
        writer = find_writer(writer_id)
        if writer.is_online and not services.keys.has(writer.service):
            raise InvalidRequest(f"{writer.name} needs a key first.")
    stores.options.choose(Options(body.translate_with, body.summarize_with))
    return read(stores, services)


def _describe(writer: Writer, services: Services) -> WriterOut:
    is_ready = (
        writer.id == LOCAL
        or writer.id in services.desk.agents
        or (writer.service is not Service.AGENT and services.keys.has(writer.service))
    )
    return WriterOut(
        id=writer.id,
        name=writer.name,
        service=writer.service,
        is_ready=is_ready,
        summary_price=summary_estimate(writer, _TWENTY_PAGES),
        translation_price=translation_price(writer),
    )
