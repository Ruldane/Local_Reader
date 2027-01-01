"""Bytes to text, for files that do not always say how they were written."""

import codecs

from reader.domain.errors import UnsupportedBook


def decode_text(content: bytes, declared: str | None = None) -> str:
    """`declared` is the encoding a file claims. It is believed only when it works."""
    return _decode(content, declared).replace("\x00", "").replace("\r\n", "\n").replace("\r", "\n")


def _decode(content: bytes, declared: str | None) -> str:
    if content.startswith((b"\xff\xfe", b"\xfe\xff")):
        return content.decode("utf-16", errors="replace")
    if b"\x00" in content[:1_000]:
        raise UnsupportedBook("This does not look like a text file.")
    for encoding in ("utf-8-sig", declared):
        try:
            if encoding and codecs.lookup(encoding):
                return content.decode(encoding)
        except (LookupError, UnicodeError):
            continue
    return content.decode("cp1252", errors="replace")
