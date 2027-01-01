"""What was asked of writers other than this PC, and how it went."""

from collections.abc import Sequence
from uuid import UUID

from psycopg import Connection
from psycopg.errors import UniqueViolation
from psycopg.types.json import Jsonb

from reader.adapters.postgres.rows import DictRow
from reader.domain.errors import InvalidRequest, NotFound
from reader.domain.requests import RequestState, WritingRequest

_COLUMNS = """id, book_id, note_id, chapter, target, sentences, writer, state, problem, cost,
              created_at"""


class RequestStore:
    def __init__(self, connection: Connection[DictRow]) -> None:
        self._db = connection

    def add(self, request: WritingRequest) -> WritingRequest:
        try:
            self._db.execute(
                """INSERT INTO requests (id, book_id, note_id, chapter, target, sentences, writer)
                   VALUES (%s, %s, %s, %s, %s, %s, %s)""",
                [
                    request.id, request.book_id, request.note_id, request.chapter, request.target,
                    Jsonb(request.sentences) if request.sentences else None, request.writer,
                ],
            )  # fmt: skip
        except UniqueViolation as error:
            raise InvalidRequest("This was already asked, and is on its way.") from error
        return self.get(request.id)

    def get(self, request_id: UUID) -> WritingRequest:
        found = self._find("WHERE id = %s", [request_id])
        if not found:
            raise NotFound("This request no longer exists.")
        return found[0]

    def of_book(self, book_id: UUID) -> list[WritingRequest]:
        """The latest request for each note and each chapter."""
        return self._find(
            """WHERE id IN (SELECT DISTINCT ON (note_id, chapter, target) id FROM requests
                            WHERE book_id = %s
                            ORDER BY note_id, chapter, target, created_at DESC)
               ORDER BY created_at""",
            [book_id],
        )

    def open_for(self, writers: Sequence[str]) -> list[WritingRequest]:
        return self._find(
            "WHERE writer = ANY(%s) AND state IN ('waiting', 'working') ORDER BY created_at",
            [list(writers)],
        )

    def take(self, request_id: UUID) -> WritingRequest | None:
        """Start on a request. None when it was cancelled, or someone else has it."""
        row = self._db.execute(
            """UPDATE requests SET state = 'working', changed_at = now()
               WHERE id = %s AND state = 'waiting' RETURNING id""",
            [request_id],
        ).fetchone()
        return self.get(request_id) if row else None

    def close(
        self,
        request_id: UUID,
        state: RequestState,
        problem: str | None = None,
        cost: float | None = None,
    ) -> None:
        """Only once: whatever arrives after the end changes nothing."""
        self._db.execute(
            """UPDATE requests SET state = %s, problem = %s, cost = coalesce(%s, cost),
                                   changed_at = now()
               WHERE id = %s AND state IN ('waiting', 'working')""",
            [state, problem, cost, request_id],
        )

    def close_interrupted(self, writers: Sequence[str]) -> None:
        """Online writers live in this program. If it stopped, so did they."""
        self._db.execute(
            """UPDATE requests SET state = 'failed', problem = %s, changed_at = now()
               WHERE writer = ANY(%s) AND state IN ('waiting', 'working')""",
            [
                "Local Reader was restarted before the end. If it had already been sent, "
                "it may have been billed.",
                list(writers),
            ],
        )

    def _find(self, where: str, values: Sequence[object]) -> list[WritingRequest]:
        rows = self._db.execute(f"SELECT {_COLUMNS} FROM requests {where}", values)
        return [WritingRequest(**{**row, "state": RequestState(row["state"])}) for row in rows]
