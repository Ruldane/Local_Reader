"""EPUB files to books."""

import dataclasses
import hashlib
import zipfile
from pathlib import Path

from reader.adapters.documents.epub_package import EpubArchive, Package, read_package, resolve
from reader.adapters.documents.images import image_extension
from reader.adapters.documents.markup import parse_markup
from reader.domain.books import Asset, Block, BlockKind, ParsedBook
from reader.domain.chapters import split_chapters
from reader.domain.errors import UnsupportedBook
from reader.domain.language import guess_language, primary_language


def parse_epub(path: Path, fallback_title: str) -> ParsedBook:
    try:
        with zipfile.ZipFile(path) as file:
            return _read_book(EpubArchive(file), fallback_title)
    except zipfile.BadZipFile as error:
        raise UnsupportedBook("This file is not a valid EPUB.") from error


def _read_book(archive: EpubArchive, fallback_title: str) -> ParsedBook:
    package = read_package(archive)
    images = _ImageShelf(archive)
    blocks: list[Block] = []
    document_starts: dict[str, int] = {}
    fragment_starts: dict[tuple[str, str], int] = {}

    for name in package.spine:
        markup = parse_markup(archive.read(name).decode("utf-8-sig", errors="replace"))
        document_starts[name] = len(blocks)
        for fragment, index in markup.anchors.items():
            fragment_starts[name, fragment] = len(blocks) + index
        blocks.extend(images.attach(name, markup.blocks))

    if not any(block.text for block in blocks):
        raise UnsupportedBook("This EPUB contains no readable text.")

    sample = " ".join(block.text for block in blocks[:200])
    cover = images.keep(package.cover) if package.cover else None
    return ParsedBook(
        title=package.title or fallback_title,
        author=package.author,
        language=primary_language(package.language) if package.language else guess_language(sample),
        chapters=tuple(
            split_chapters(blocks, _chapter_starts(package, document_starts, fragment_starts))
        ),
        assets=tuple(images.assets.values()),
        cover=cover,
    )


def _chapter_starts(
    package: Package, documents: dict[str, int], fragments: dict[tuple[str, str], int]
) -> list[tuple[int, str]]:
    starts = [
        (fragments.get((entry.path, entry.fragment), documents[entry.path]), entry.title)
        for entry in package.contents
        if entry.path in documents
    ]
    return starts or [(index, "") for index in documents.values()]


class _ImageShelf:
    """Keeps each image once, under a name made from its content."""

    def __init__(self, archive: EpubArchive) -> None:
        self._archive = archive
        self.assets: dict[str, Asset] = {}

    def attach(self, document: str, blocks: list[Block]) -> list[Block]:
        """Point image blocks at kept assets. The list keeps its length: anchors count on it."""
        return [self._attach_one(document, block) for block in blocks]

    def _attach_one(self, document: str, block: Block) -> Block:
        if block.kind is not BlockKind.IMAGE:
            return block
        name = self.keep(resolve(document, block.asset or ""))
        return dataclasses.replace(block, asset=name) if name else Block(BlockKind.DIVIDER)

    def keep(self, path: str) -> str | None:
        if path not in self._archive:
            return None
        content = self._archive.read(path)
        extension = image_extension(content)
        if extension is None:
            return None
        name = f"{hashlib.sha256(content).hexdigest()[:24]}.{extension}"
        self.assets.setdefault(name, Asset(name, content))
        return name
