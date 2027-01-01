"""Save a passage. The quote is read from the book, never trusted from the client."""

from uuid import UUID

from reader.domain.anchors import Span, slice_block
from reader.domain.highlights import HighlightColor, draft_highlight
from reader.domain.library import HighlightRecord
from reader.use_cases.ports import Library


def keep_highlight(
    library: Library, book_id: UUID, span: Span, color: HighlightColor, note: str
) -> HighlightRecord:
    blocks = library.books.passage_blocks(book_id, span)
    parts = (slice_block(block.content.text, block.number, span) for block in blocks)
    quote = "\n".join(part for part in parts if part.strip())
    return library.highlights.add(book_id, draft_highlight(span, quote, color, note))
