"""Opening the EPUB container: the archive, its manifest, reading order and contents table."""

import posixpath
import zipfile
from collections.abc import Iterator
from dataclasses import dataclass
from urllib.parse import unquote
from xml.etree.ElementTree import Element

from reader.adapters.documents.archive import BookArchive
from reader.domain.errors import UnsupportedBook

_DC = "{http://purl.org/dc/elements/1.1/}"


@dataclass(frozen=True)
class ContentsEntry:
    title: str
    path: str
    fragment: str
    level: int = 0  # how many entries it is nested in


@dataclass(frozen=True)
class Package:
    title: str
    author: str
    language: str
    spine: tuple[str, ...]
    contents: tuple[ContentsEntry, ...]
    cover: str | None


class EpubArchive(BookArchive):
    def __init__(self, archive: zipfile.ZipFile) -> None:
        super().__init__(archive, "EPUB")
        if self._is_protected():
            raise UnsupportedBook("This book is protected, so Local Reader cannot open it.")

    def _is_protected(self) -> bool:
        if "META-INF/rights.xml" in self._names:
            return True
        if "META-INF/encryption.xml" not in self._names:
            return False
        # Embedded fonts may be scrambled in an open book. Scrambled pages mean protection.
        listing = self.read("META-INF/encryption.xml").decode("utf-8", errors="replace")
        return any(ending in listing for ending in (".xhtml", ".html", ".htm"))


def read_package(archive: EpubArchive) -> Package:
    container = archive.read_xml("META-INF/container.xml")
    rootfile = container.find(".//{*}rootfile")
    if rootfile is None:
        raise UnsupportedBook("This EPUB is damaged: it does not say where the book starts.")
    package_path = rootfile.get("full-path", "")
    package = archive.read_xml(package_path)
    items = {
        item.get("id", ""): (resolve(package_path, item.get("href", "")), item)
        for item in package.iterfind(".//{*}manifest/{*}item")
    }
    spine = tuple(
        items[ref][0]
        for itemref in package.iterfind(".//{*}spine/{*}itemref")
        if (ref := itemref.get("idref", "")) in items and items[ref][0] in archive
    )
    return Package(
        title=_text(package, "title"),
        author=", ".join(filter(None, (_clean(e) for e in package.iter(f"{_DC}creator")))),
        language=_text(package, "language"),
        spine=spine,
        contents=_read_contents(archive, package, items),
        cover=_find_cover(package, items),
    )


def resolve(base: str, href: str) -> str:
    """Resolve a link inside the archive. The result is only ever used as an archive key."""
    return posixpath.normpath(posixpath.join(posixpath.dirname(base), unquote(href)))


def _read_contents(
    archive: EpubArchive, package: Element, items: dict[str, tuple[str, Element]]
) -> tuple[ContentsEntry, ...]:
    for path, item in items.values():
        if "nav" in item.get("properties", "").split() and path in archive:
            navs = archive.read_xml(path).iterfind(".//{*}nav")
            wanted = [n for n in navs if "toc" in " ".join(n.attrib.values()).split()]
            links = [found for nav in wanted[:1] for found in _nested(nav, "a", "li")]
            if links:
                return tuple(
                    _entry(path, _clean(a), a.get("href", ""), level - 1) for a, level in links
                )
    spine = package.find(".//{*}spine")
    ncx_path = items.get(spine.get("toc", "") if spine is not None else "", ("", None))[0]
    if ncx_path in archive:
        return tuple(
            _entry(ncx_path, _clean(label), content.get("src", ""), level)
            for point, level in _nested(archive.read_xml(ncx_path), "navPoint", "navPoint")
            if (label := point.find("{*}navLabel")) is not None
            and (content := point.find("{*}content")) is not None
        )
    return ()


def _nested(
    element: Element, wanted: str, holder: str, level: int = 0
) -> Iterator[tuple[Element, int]]:
    """Every `wanted` element in order, with the number of `holder` elements around it."""
    for child in element:
        name = child.tag.rpartition("}")[2] if isinstance(child.tag, str) else ""
        if name == wanted:
            yield child, level
        yield from _nested(child, wanted, holder, level + (name == holder))


def _entry(base: str, title: str, href: str, level: int) -> ContentsEntry:
    path, _, fragment = href.partition("#")
    place = resolve(base, path) if path else base
    return ContentsEntry(title, place, unquote(fragment), max(0, level))


def _find_cover(package: Element, items: dict[str, tuple[str, Element]]) -> str | None:
    for path, item in items.values():
        if "cover-image" in item.get("properties", "").split():
            return path
    for meta in package.iterfind(".//{*}metadata/{*}meta"):
        if meta.get("name") == "cover" and meta.get("content", "") in items:
            return items[meta.get("content", "")][0]
    return None


def _text(package: Element, name: str) -> str:
    element = package.find(f".//{_DC}{name}")
    return _clean(element) if element is not None else ""


def _clean(element: Element) -> str:
    return " ".join("".join(element.itertext()).split())
