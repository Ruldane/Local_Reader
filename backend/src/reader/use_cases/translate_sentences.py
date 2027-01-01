"""Translate sentences of a book, asking the engine only for the ones never seen before."""

from collections.abc import Callable, Mapping, Sequence
from contextlib import AbstractContextManager
from hashlib import sha256
from typing import Protocol
from uuid import UUID

from reader.domain.errors import EngineUnavailable, InvalidRequest
from reader.domain.library import BookRecord


class Translator(Protocol):
    def translate(self, source: str, target: str, sentences: Sequence[str]) -> list[str]: ...


class Books(Protocol):
    def get(self, book_id: UUID) -> BookRecord: ...


class Translations(Protocol):
    def known(self, book_id: UUID, target: str, digests: Sequence[str]) -> dict[str, str]: ...
    def save(self, book_id: UUID, target: str, texts: Mapping[str, str]) -> None: ...


class TranslationsTransaction(Protocol):
    @property
    def books(self) -> Books: ...
    @property
    def translations(self) -> Translations: ...


def translate_sentences(
    book_id: UUID,
    target: str,
    sentences: Sequence[str],
    translator: Translator,
    transaction: Callable[[], AbstractContextManager[TranslationsTransaction]],
    may_leave_gaps: bool = False,
) -> list[str | None]:
    """Return one translation per sentence, in the same order.

    With `may_leave_gaps`, a sentence nobody translated yet is None when the engine is not there.
    """
    digests = {sentence: sha256(sentence.encode()).hexdigest() for sentence in sentences}
    with transaction() as library:
        source = library.books.get(book_id).language
        known = library.translations.known(book_id, target, list(digests.values()))
    if source == target:
        raise InvalidRequest("This book is already in this language.")
    missing = [sentence for sentence, digest in digests.items() if digest not in known]
    if missing:
        # The engine can take seconds, so no transaction is open meanwhile.
        try:
            made = translator.translate(source, target, missing)
        except EngineUnavailable:
            if not may_leave_gaps:
                raise
            return [known.get(digests[sentence]) for sentence in sentences]
        new = {digests[s]: text for s, text in zip(missing, made, strict=True)}
        with transaction() as library:
            library.translations.save(book_id, target, new)
        known |= new
    return [known[digests[sentence]] for sentence in sentences]
