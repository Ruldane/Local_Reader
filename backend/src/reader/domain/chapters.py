"""Cutting a flat list of blocks into chapters."""

from collections.abc import Iterable, Mapping, Sequence
from types import MappingProxyType

from reader.domain.books import Block, BlockKind, Chapter

OPENING_TITLE = "Opening"
_ALL_ALIKE: Mapping[int, int] = MappingProxyType({})


def split_chapters(
    blocks: Sequence[Block],
    starts: Iterable[tuple[int, str]],
    levels: Mapping[int, int] = _ALL_ALIKE,
) -> list[Chapter]:
    """Cut `blocks` at each `(index, title)`. Text before the first cut becomes an opening.

    `levels` says how deep the chapter that starts at an index is, for those that are not on top.
    """
    cuts: dict[int, str] = {}
    for index, title in starts:
        if 0 <= index < len(blocks):
            cuts.setdefault(index, title.strip())
    if 0 not in cuts:
        cuts[0] = first_heading(blocks[: min(cuts, default=len(blocks))]) or OPENING_TITLE

    ordered = sorted(cuts)
    ends = [*ordered[1:], len(blocks)]
    chapters: list[Chapter] = []
    for start, end in zip(ordered, ends, strict=True):
        part = tuple(blocks[start:end])
        if part:
            number = len(chapters) + 1
            title = cuts[start] or first_heading(part) or f"Part {number}"
            chapters.append(Chapter(title, part, levels.get(start, 0)))
    return chapters


def first_heading(blocks: Sequence[Block]) -> str | None:
    return next((b.text for b in blocks if b.kind is BlockKind.HEADING and b.text), None)
