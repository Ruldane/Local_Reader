"""Bounded, read only access to the files inside a zipped book."""

import zipfile
from xml.etree.ElementTree import Element, ParseError

from defusedxml import DefusedXmlException
from defusedxml.ElementTree import fromstring

from reader.domain.errors import UnsupportedBook

_LARGEST_ENTRY = 60 * 1024 * 1024
_LARGEST_ARCHIVE = 600 * 1024 * 1024
_MOST_ENTRIES = 20_000


class BookArchive:
    """`kind` is what the reader calls the file, as in "This EPUB is damaged"."""

    def __init__(self, archive: zipfile.ZipFile, kind: str) -> None:
        self._archive = archive
        self._kind = kind
        entries = archive.infolist()
        if len(entries) > _MOST_ENTRIES or sum(e.file_size for e in entries) > _LARGEST_ARCHIVE:
            raise UnsupportedBook(f"This {kind} is too large to open safely.")
        self._names = {e.filename for e in entries}

    def __contains__(self, name: str) -> bool:
        return name in self._names

    def read(self, name: str) -> bytes:
        try:
            info = self._archive.getinfo(name)
            if info.file_size > _LARGEST_ENTRY:
                raise UnsupportedBook(
                    f"This {self._kind} holds a file that is too large to open safely."
                )
            return self._archive.read(info)
        except (KeyError, zipfile.BadZipFile, RuntimeError, NotImplementedError) as error:
            raise UnsupportedBook(
                f"This {self._kind} is damaged: a file inside is unreadable."
            ) from error

    def read_xml(self, name: str) -> Element:
        try:
            root: Element = fromstring(self.read(name), forbid_dtd=False)
            return root
        except (ParseError, DefusedXmlException) as error:
            raise UnsupportedBook(
                f"This {self._kind} is damaged: its index is unreadable."
            ) from error
