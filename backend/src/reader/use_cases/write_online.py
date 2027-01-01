"""Have an online model do what was asked, one step at a time, and keep what passes the checks."""

import json
import logging
from collections.abc import Callable
from contextlib import AbstractContextManager
from dataclasses import asdict, dataclass
from typing import Protocol
from uuid import UUID

from reader.domain.errors import ReaderError, WritingFailed
from reader.domain.material import write_material
from reader.domain.requests import RequestState, WritingRequest, cut_in_batches, write_batch
from reader.domain.summary import Summary
from reader.domain.writers import Writer, find_writer
from reader.use_cases.keep_writing import keep_summary, keep_translation, missing_sentences
from reader.use_cases.ports import Library
from reader.use_cases.session_material import session_material

type Transaction = Callable[[], AbstractContextManager[Library]]


class OnlineModels(Protocol):
    """Each call is billed once, and never made again without being asked."""

    def summarize(self, writer: Writer, content: str) -> tuple[Summary, float]: ...
    def translate(self, writer: Writer, content: str) -> tuple[dict[int, str], float]: ...


@dataclass
class _Bill:
    spent: float = 0


def write_online(request_id: UUID, transaction: Transaction, models: OnlineModels) -> None:
    """Never raises: what went wrong is kept with the request, where the reader sees it."""
    with transaction() as library:
        request = library.requests.take(request_id)
    if request is None:
        return
    bill = _Bill()
    problem = None
    try:
        if request.note_id:
            _summarize(request, transaction, models, bill)
        else:
            _translate(request, transaction, models, bill)
    except ReaderError as error:
        problem = str(error)
    except Exception:
        problem = "Something unexpected stopped the writer. What was there before is unchanged."
        logging.getLogger(__name__).exception("Request %s failed", request_id)
    finally:
        state = RequestState.FAILED if problem else RequestState.DONE
        with transaction() as library:
            library.requests.close(request_id, state, problem, bill.spent)


def _summarize(
    request: WritingRequest, transaction: Transaction, models: OnlineModels, bill: _Bill
) -> None:
    assert request.note_id
    writer = find_writer(request.writer)
    with transaction() as library:
        content = write_material(session_material(library, request.note_id))
    summary, cost = models.summarize(writer, content)
    bill.spent += cost
    with transaction() as library:
        problems = keep_summary(library, request.id, summary, False, bill.spent)
    if not problems:
        return
    remarks = "\n".join(f"* {problem.text}" for problem in problems)
    again = (
        f"{content}\n\n<your_draft>\n{json.dumps(asdict(summary))}\n</your_draft>\n\n"
        "The checks found this in your draft. Correct it and hand over the whole summary:\n"
        f"{remarks}"
    )
    summary, cost = models.summarize(writer, again)
    bill.spent += cost
    with transaction() as library:
        problems = keep_summary(library, request.id, summary, True, bill.spent)
    if problems:
        raise WritingFailed(
            f"{writer.name} cited or quoted something that is not in what you read, twice. "
            "Its summary was thrown away, and the note made on this PC is unchanged."
        )


def _translate(
    request: WritingRequest, transaction: Transaction, models: OnlineModels, bill: _Bill
) -> None:
    writer = find_writer(request.writer)
    with transaction() as library:
        title = library.books.get(request.book_id).title
        missing = missing_sentences(library, request)
    for batch in cut_in_batches(request.sentences or []):
        if not any(number - 1 in batch for number in missing):
            continue  # kept from an earlier request, and paid for already
        made, cost = models.translate(writer, write_batch(request, title, batch))
        bill.spent += cost
        inside = {number: text for number, text in made.items() if number - 1 in batch}
        with transaction() as library:
            problems, missing = keep_translation(library, request.id, inside)
            if problems:
                # One odd sentence must not cost the reader the whole batch.
                for number, text in inside.items():
                    _, missing = keep_translation(library, request.id, {number: text})
    if missing:
        raise WritingFailed(
            f"{len(missing)} sentences were not translated properly. They keep their translation "
            "from this PC, and the others are saved."
        )
