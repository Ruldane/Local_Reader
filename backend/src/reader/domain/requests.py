"""Something asked of a writer other than this PC: one summary, or one chapter to translate."""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum
from uuid import UUID


class RequestState(StrEnum):
    WAITING = "waiting"
    WORKING = "working"
    DONE = "done"
    FAILED = "failed"


@dataclass(frozen=True)
class WritingRequest:
    id: UUID
    book_id: UUID
    note_id: UUID | None
    chapter: int | None
    target: str | None
    sentences: list[str] | None
    writer: str
    state: RequestState
    problem: str | None
    cost: float | None
    created_at: datetime


_LANGUAGES = {"en": "English", "fr": "French"}
_WORDS_PER_BATCH = 1_200
_LONG_ENOUGH_TO_COMPARE = 60  # characters


def cut_in_batches(sentences: Sequence[str]) -> list[range]:
    """Whole sentences, few enough that a writer stays careful until the last one."""
    batches: list[range] = []
    start = words = 0
    for index, sentence in enumerate(sentences):
        size = len(sentence.split())
        if index > start and words + size > _WORDS_PER_BATCH:
            batches.append(range(start, index))
            start, words = index, 0
        words += size
    return [*batches, range(start, len(sentences))] if sentences else []


def write_batch(request: WritingRequest, title: str, batch: range) -> str:
    """Numbered sentences, with a few before them so that `she` and `it` keep their meaning."""
    sentences = request.sentences or []
    before = sentences[max(0, batch.start - 6) : batch.start]
    lines = [f"Book: {title}", f"Translate into: {_LANGUAGES[request.target or 'en']}", ""]
    if before:
        lines += ["<just_before>", *before, "</just_before>", ""]
    lines.append("<sentences>")
    lines += [f"[{number + 1}] {sentences[number]}" for number in batch]
    return "\n".join([*lines, "</sentences>"])


def check_translation(source: Sequence[str], made: Mapping[int, str]) -> list[str]:
    """`made` is by sentence number, starting at 1."""
    problems = []
    for number, text in sorted(made.items()):
        if not 1 <= number <= len(source):
            problems.append(f"There is no sentence {number}.")
            continue
        original = source[number - 1]
        lost = [code for code in _codes(original) if code not in text]
        if not text.strip():
            problems.append(f"Sentence {number} is empty.")
        elif lost:
            problems.append(f"Sentence {number} must keep {', '.join(lost)} unchanged.")
        elif len(original) > _LONG_ENOUGH_TO_COMPARE and not (
            0.35 <= len(text) / len(original) <= 3
        ):
            problems.append(f"Sentence {number} has a strange length. Translate all of it, alone.")
    return problems


def _codes(text: str) -> list[str]:
    return [f"`{part}`" for part in text.split("`")[1::2] if part]
