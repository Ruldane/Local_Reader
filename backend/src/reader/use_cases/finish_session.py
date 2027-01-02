"""Close the reading session and write its note."""

from collections.abc import Callable, Sequence
from contextlib import AbstractContextManager
from dataclasses import replace
from datetime import date
from uuid import UUID

from reader.domain.anchors import Anchor, Span, intersection, merge_spans, slice_block
from reader.domain.books import BlockKind
from reader.domain.errors import InvalidRequest, NotFound
from reader.domain.key_sentences import pick_key_sentences
from reader.domain.library import BookRecord, ChapterRecord, NoteRecord, SessionRecord
from reader.domain.session_note import (
    CoveredSection,
    KeptPassage,
    NoteContent,
    describe_pages,
    note_file_name,
    note_title,
    write_note,
)
from reader.domain.whole_chapter import Unit, say_share, share_read, unit_at
from reader.use_cases.kept_passages import kept_for_next_note
from reader.use_cases.ports import Library
from reader.use_cases.where_to_resume import chapter_at, where_to_resume

type ToEnglish = Callable[[Sequence[str]], list[str]]


type Transaction = Callable[[], AbstractContextManager[Library]]


def finish_session(
    transaction: Transaction,
    book_id: UUID,
    day: date,
    to_english: ToEnglish | None = None,
    opening: int | None = None,
) -> NoteRecord:
    """Close the session with a note on what was read, or on the whole chapter that has `opening`.

    `to_english` translates from the language of the book. Notes work without it.
    """
    with transaction() as library:
        unit = _whole_chapter(library, book_id, opening) if opening is not None else None
        session, content = _what_to_write(library, book_id, day, unit)
    # Translating can take seconds, so it happens outside any transaction.
    if to_english and content.language != "en":
        content = _translated(content, to_english)
    with transaction() as library:
        now_open = library.sessions.open_session(book_id)
        if now_open is None or now_open.id != session.id:
            raise InvalidRequest("This session is already finished. Its note is in the list.")
        note = library.sessions.add_note(
            book_id,
            session.id,
            note_title(content),
            note_file_name(content),
            write_note(content),
            unit.span if unit else None,
        )
        library.sessions.finish(session.id)
        return note


def _whole_chapter(library: Library, book_id: UUID, opening: int) -> Unit:
    library.books.get(book_id)
    chapters = library.books.chapters(book_id)
    if not 0 <= opening < len(chapters):
        raise NotFound("This book has no such chapter.")
    unit = unit_at(chapters, opening)
    if not unit.words:
        raise InvalidRequest("There is no text to summarize here.")
    return unit


def _what_to_write(
    library: Library, book_id: UUID, day: date, unit: Unit | None
) -> tuple[SessionRecord, NoteContent]:
    book = library.books.get(book_id)
    session = library.sessions.open_session(book_id)
    passages = library.sessions.passages(session.id) if session else []
    kept = kept_for_next_note(library, book_id)
    if not unit and not passages and not kept:
        raise InvalidRequest("Nothing has been read or sent to your notes since the last note.")
    if session is None:
        session = library.sessions.open_or_start(book_id)

    chapters = library.books.chapters(book_id)
    spans = [unit.span] if unit else merge_spans(passage.span for passage in passages)
    sections = _covered_sections(library, book, chapters, spans)
    if unit:
        read = library.sessions.coverage(book_id).get(book_id, [])
        sections = [
            replace(section, where=say_share(share_read([chapter], read)))
            for section, chapter in zip(sections, unit.sections, strict=True)
        ]
    content = NoteContent(
        book_title=book.title,
        author=book.author,
        language=book.language,
        session_number=session.number,
        day=day,
        minutes=max(1, round(sum(p.seconds for p in passages) / 60)) if passages else 0,
        sections=sections,
        highlights=[
            KeptPassage(chapter_at(chapters, h.span.start.block).title, h.quote, h.note)
            for h in kept
        ],
        resume_at=where_to_resume(library, book, chapters),
        whole_chapter=unit.title if unit else "",
    )
    return session, content


def _translated(content: NoteContent, to_english: ToEnglish) -> NoteContent:
    chosen = [sentence for section in content.sections for sentence in section.key_sentences]
    english = iter(to_english(chosen) if chosen else [])
    sections = [
        replace(section, key_sentences=tuple(next(english) for _ in section.key_sentences))
        for section in content.sections
    ]
    return replace(content, sections=sections, is_translated=True)


def _covered_sections(
    library: Library, book: BookRecord, chapters: Sequence[ChapterRecord], spans: Sequence[Span]
) -> list[CoveredSection]:
    """One section per chapter. Skipped passages are never read, not even to summarize."""
    texts: list[str] = []
    places: list[tuple[str, str]] = []
    for chapter in chapters:
        whole = Span(Anchor(chapter.first_block), Anchor(chapter.last_block + 1))
        parts = [part for span in spans if (part := intersection(span, whole))]
        if not parts:
            continue
        pieces: list[str] = []
        pages: list[int] = []
        words = 0
        for part in parts:
            for block in library.books.blocks(book.id, part.start.block, part.end.block):
                text = slice_block(block.content.text, block.number, part)
                if block.content.kind is not BlockKind.HEADING:
                    pieces.append(text)
                words += len(text.split())
                if text and block.content.page:
                    pages.append(block.content.page)
        texts.append("\n".join(pieces))
        places.append((chapter.title, _describe(pages, words, chapter.word_count)))
    sentences = pick_key_sentences(texts)
    return [
        CoveredSection(title, where, tuple(chosen))
        for (title, where), chosen in zip(places, sentences, strict=True)
    ]


def _describe(pages: Sequence[int], words: int, chapter_words: int) -> str:
    if pages:
        return describe_pages(pages)
    share = min(100, round(100 * words / chapter_words)) if chapter_words else 100
    return "all of it" if share >= 98 else f"{max(1, share)}% of it"
