"""XHTML to blocks.

Only text, headings, emphasis and images survive. Scripts, styles, links and every other
tag are dropped here, so nothing a book contains can run in the reader.
"""

from collections.abc import Collection
from dataclasses import dataclass, field
from html.parser import HTMLParser

from reader.domain.books import Block, BlockKind, Mark, MarkStyle

_HEADINGS = {f"h{n}": n for n in range(1, 7)}
_BREAKS_BLOCK = {
    "address", "article", "aside", "blockquote", "body", "dd", "div", "dl", "dt", "figcaption",
    "figure", "footer", "header", "li", "main", "ol", "p", "pre", "section", "table", "tr", "ul",
    *_HEADINGS,
}  # fmt: skip
_IGNORED = {"script", "style", "head", "template", "svg", "math", "noscript"}
_MARKS = {
    "em": MarkStyle.EMPHASIS,
    "i": MarkStyle.EMPHASIS,
    "cite": MarkStyle.EMPHASIS,
    "strong": MarkStyle.STRONG,
    "b": MarkStyle.STRONG,
}

_LONGEST_CELL = 80  # a longer one is text laid out with a table, and keeps its paragraphs
_CELL_GAP = "  "


@dataclass
class MarkupResult:
    """`anchors` maps an element id to the block it starts in. Image `asset` is the raw `src`."""

    blocks: list[Block] = field(default_factory=list)
    anchors: dict[str, int] = field(default_factory=dict)


def parse_markup(markup: str, leave_out: Collection[str] = ()) -> MarkupResult:
    """`leave_out` names more tags to drop, with everything inside them."""
    builder = _BlockBuilder({*_IGNORED, *leave_out})
    builder.feed(markup)
    builder.close()
    builder.flush()
    return builder.result


class _BlockBuilder(HTMLParser):
    def __init__(self, ignored: Collection[str]) -> None:
        super().__init__(convert_charrefs=True)
        self._ignored = ignored
        self.result = MarkupResult()
        self._text = ""
        self._marks: list[Mark] = []
        self._open_marks: list[tuple[str, int]] = []
        self._containers: list[str] = []
        self._ignored_depth = 0
        self._rows: list[int] = []  # the block where each open table row starts

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "body":
            self._ignored_depth = 0  # a page may open its body without closing its head
        if tag in self._ignored:
            self._ignored_depth += 1
        if self._ignored_depth:
            return
        values = dict(attrs)
        if tag in _BREAKS_BLOCK:
            self.flush()
            self._containers.append(tag)
        if tag == "tr":
            self._rows.append(len(self.result.blocks))
        if identifier := values.get("id"):
            self.result.anchors.setdefault(identifier, len(self.result.blocks))
        if tag in _MARKS:
            self._open_marks.append((tag, len(self._text)))
        elif tag == "br":
            self._text = self._text.rstrip(" ") + "\n"
        elif tag == "hr":
            self._add(Block(BlockKind.DIVIDER))
        elif tag == "img" and values.get("src"):
            alt = " ".join((values.get("alt") or "").split())
            self._add(Block(BlockKind.IMAGE, alt, asset=values["src"]))
        elif tag in {"td", "th"} and self._text.strip():
            self._text += _CELL_GAP

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self.handle_starttag(tag, attrs)
        self.handle_endtag(tag)

    def handle_endtag(self, tag: str) -> None:
        if tag in self._ignored:
            self._ignored_depth = max(0, self._ignored_depth - 1)
            return
        if self._ignored_depth:
            return
        if tag in _MARKS:
            self._close_mark(tag)
        elif tag in _BREAKS_BLOCK:
            self.flush()
            if tag in self._containers:
                while self._containers.pop() != tag:
                    pass
            if tag == "tr" and self._rows:
                self._join_cells(self._rows.pop())

    def handle_data(self, data: str) -> None:
        if self._ignored_depth:
            return
        if "pre" in self._containers:
            self._text += data
            return
        collapsed = " ".join(data.split())
        if data[:1].isspace() and self._text and not self._text[-1].isspace():
            self._text += " "
        self._text += collapsed
        if collapsed and data[-1:].isspace():
            self._text += " "

    def flush(self) -> None:
        """Close the current block, if it holds any text."""
        reopened = [tag for tag, _ in self._open_marks]
        for tag in reversed(reopened):
            self._close_mark(tag)
        text = self._text.rstrip()
        if text.strip():
            marks = tuple(
                Mark(m.start, min(m.end, len(text)), m.style)
                for m in self._marks
                if m.start < len(text)
            )
            self.result.blocks.append(Block(self._kind(), text, marks, self._level()))
        self._text = ""
        self._marks = []
        self._open_marks = [(tag, 0) for tag in reopened]

    def _join_cells(self, start: int) -> None:
        """Word and many sites put a paragraph in every cell. A short row is still one line."""
        cells = self.result.blocks[start:]
        if len(cells) < 2 or any(
            cell.kind is not BlockKind.PARAGRAPH or len(cell.text) > _LONGEST_CELL for cell in cells
        ):
            return
        text = ""
        marks: list[Mark] = []
        for cell in cells:
            text += _CELL_GAP if text else ""
            marks += [Mark(m.start + len(text), m.end + len(text), m.style) for m in cell.marks]
            text += cell.text
        self.result.blocks[start:] = [Block(BlockKind.PARAGRAPH, text, tuple(marks))]
        for name, block in self.result.anchors.items():
            self.result.anchors[name] = min(block, start)

    def _add(self, block: Block) -> None:
        self.flush()
        self.result.blocks.append(block)

    def _close_mark(self, tag: str) -> None:
        for index in range(len(self._open_marks) - 1, -1, -1):
            name, start = self._open_marks[index]
            if name == tag:
                del self._open_marks[index]
                if start < len(self._text):
                    self._marks.append(Mark(start, len(self._text), _MARKS[tag]))
                return

    def _kind(self) -> BlockKind:
        if self._level():
            return BlockKind.HEADING
        for tag, kind in (
            ("pre", BlockKind.CODE),
            ("li", BlockKind.ITEM),
            ("blockquote", BlockKind.QUOTE),
        ):
            if tag in self._containers:
                return kind
        return BlockKind.PARAGRAPH

    def _level(self) -> int:
        return next((_HEADINGS[t] for t in reversed(self._containers) if t in _HEADINGS), 0)
