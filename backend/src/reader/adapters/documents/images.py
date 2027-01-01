"""Keeping the images of a book. Formats are recognized by content, never by file name."""

import base64
import binascii
import hashlib

from reader.domain.books import Asset

_SIGNATURES = {
    b"\xff\xd8\xff": "jpg",
    b"\x89PNG\r\n\x1a\n": "png",
    b"GIF87a": "gif",
    b"GIF89a": "gif",
}


def image_extension(content: bytes) -> str | None:
    """Return the extension, or None for anything else. SVG is refused: it can hold scripts."""
    for signature, extension in _SIGNATURES.items():
        if content.startswith(signature):
            return extension
    if content[:4] == b"RIFF" and content[8:12] == b"WEBP":
        return "webp"
    return None


class ImageShelf:
    """Keeps each image once, under a name made from its content."""

    def __init__(self) -> None:
        self.assets: dict[str, Asset] = {}

    def keep(self, content: bytes) -> str | None:
        extension = image_extension(content)
        if extension is None:
            return None
        name = f"{hashlib.sha256(content).hexdigest()[:24]}.{extension}"
        self.assets.setdefault(name, Asset(name, content))
        return name

    def keep_inline(self, source: str) -> str | None:
        """An image written inside the page itself, as a `data:` address."""
        head, _, body = source.partition(",")
        if not head.startswith("data:image/") or not head.endswith(";base64"):
            return None
        try:
            return self.keep(base64.b64decode(body))
        except (binascii.Error, ValueError):
            return None
