"""Recognizing safe image formats by content, never by file name."""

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
