"""Collect what was read in a finished session, for a writer and for nobody else."""

from collections.abc import Sequence
from uuid import UUID

from reader.domain.anchors import Anchor, Span, intersection, merge_spans, slice_block
from reader.domain.books import BlockKind
from reader.domain.errors import InvalidRequest
from reader.domain.library import BlockRecord, ChapterRecord
from reader.domain.material import Material, Source, Stretch
from reader.use_cases.kept_passages import kept_in_note
from reader.use_cases.ports import Library


def session_material(library: Library, note_id: UUID) -> Material:
    note = library.sessions.note(note_id)
    session = library.sessions.session_of_note(note_id)
    book = library.books.get(note.book_id)
    passages = library.sessions.passages(session.id)
    # With nothing read, the note is about the passages the reader chose.
    spans = merge_spans(kept.span for kept in passages or kept_in_note(library, session))
    stretches: list[Stretch] = []
    sources = 0
    last_word: int | None = None
    for chapter in library.books.chapters(book.id):
        whole = Span(Anchor(chapter.first_block), Anchor(chapter.last_block + 1))
        for span in spans:
            part = intersection(span, whole)
            if part is None:
                continue
            blocks = library.books.blocks(book.id, part.start.block, part.end.block)
            found = _sources(blocks, part, sources + 1)
            if not found:
                continue
            sources += len(found)
            start = blocks[0].first_word + _words(blocks[0].content.text[: part.start.offset])
            end = start + sum(
                _words(slice_block(block.content.text, block.number, part)) for block in blocks
            )
            skipped = max(0, start - last_word) if last_word is not None else 0
            stretches.append(
                Stretch(chapter.title, _where(chapter, start, end), tuple(found), skipped)
            )
            last_word = end
    if not stretches:
        raise InvalidRequest("This session has no text to summarize.")
    earlier = library.sessions.earlier_reminders(note_id)
    return Material(book.title, book.author, book.language, tuple(stretches), tuple(earlier))


def _sources(blocks: Sequence[BlockRecord], part: Span, first: int) -> list[Source]:
    found: list[Source] = []
    for block in blocks:
        text = slice_block(block.content.text, block.number, part).strip()
        if block.content.kind is BlockKind.CODE:
            text = f"`{text}`" if text else ""
        if any(character.isalnum() for character in text):
            found.append(Source(f"s{first + len(found)}", text, block.content.page))
    return found


def _where(chapter: ChapterRecord, start: int, end: int) -> str:
    """Said in the same words a reader would use, because it ends up in front of one."""
    size = max(1, chapter.word_count)
    low = round(100 * (start - chapter.first_word) / size)
    high = round(100 * (end - chapter.first_word) / size)
    if low <= 1 and high >= 98:
        return "all of it"
    if low <= 1:
        return f"from the start to {high}%"
    return f"from {low}% to the end" if high >= 98 else f"from {low}% to {high}%"


def _words(text: str) -> int:
    return len(text.split())
