"""What is inside a line of Markdown: emphasis, code, links and images."""

import re
from html import escape, unescape

type Links = dict[str, str]

_LINK_ADDRESS = re.compile(r"^ {0,3}\[(?!\^)([^\]]+)\]:[ \t]*<?(\S+?)>?(?:[ \t]+[\"'(].*)?$")
_NOTE_TEXT = re.compile(r"^ {0,3}\[\^([^\]]+)\]:[ \t]*")
_FENCE = re.compile(r"^ {0,3}(?:`{3,}|~{3,})")

_CODE = re.compile(r"(?<!`)(`+)(?!`)(.+?)(?<!`)\1(?!`)", re.DOTALL)
_ESCAPED = re.compile(r"\\([!-/:-@\[-`{-~])")
# Tags people write inside Markdown. Any other `<word>` is text, and must not vanish.
_TAG = re.compile(
    r"</?(?:a|b|br|center|cite|details|div|em|h[1-6]|hr|i|img|kbd|li|mark|ol|p|pre|small|span"
    r"|strong|sub|summary|sup|table|tbody|td|th|thead|tr|u|ul)\b[^<>]*>",
    re.IGNORECASE,
)
_ADDRESS = re.compile(r"<((?:https?://|mailto:)[^\s<>]+)>")
_EMBED = re.compile(r"!\[\[([^\[\]|]+)(?:\|[^\[\]]*)?\]\]")
_WIKI_LINK = re.compile(r"\[\[([^\[\]|]+)(?:\|([^\[\]]+))?\]\]")
_TARGET = r"\([ \t]*<?((?:[^\s()<>]|\([^\s()]*\))*)>?(?:\s+(?:\"[^\"]*\"|'[^']*'))?[ \t]*\)"
_IMAGE = re.compile(r"!\[([^\[\]]*)\]" + _TARGET)
_IMAGE_BY_NAME = re.compile(r"!\[([^\[\]]*)\]\[([^\[\]]*)\]")
_LINK = re.compile(r"\[([^\[\]]+)\]" + _TARGET)
_LINK_BY_NAME = re.compile(r"\[([^\[\]]+)\]\[([^\[\]]*)\]")
_NOTE = re.compile(r"\[\^([^\[\]]+)\]")
_STRONG = re.compile(r"(\*\*|(?<!\w)__)(?=\S)(.+?)(?<=\S)\1(?!\w(?<=_\w))", re.DOTALL)
_EMPHASIS = re.compile(
    r"(?<![*\\])\*(?![*\s])([^*]+?)(?<!\s)\*(?!\*)|(?<!\w)_(?=\S)([^_]+?)(?<=\S)_(?!\w)"
)
_STRUCK_OR_MARKED = re.compile(r"(~~|==)(?=\S)(.+?)(?<=\S)\1")
_HARD_BREAK = re.compile(r"(?: {2,}|\\)\n")
_KEPT = re.compile(r"\x00(\d+)\x00")


def take_links(lines: list[str]) -> tuple[list[str], Links]:
    """Lines that only give the address of a link are not text. Footnotes are."""
    links: Links = {}
    kept: list[str] = []
    is_code = False
    for line in lines:
        if _FENCE.match(line):
            is_code = not is_code
        address = None if is_code else _LINK_ADDRESS.match(line)
        if address:
            links[address[1].lower()] = address[2]
        else:
            kept.append(line if is_code else _NOTE_TEXT.sub(r"[\1] ", line))
    return kept, links


def render_line(text: str, links: Links) -> str:
    """Code and tags are set aside first, so that nothing inside them is read as Markdown."""
    aside: list[str] = []

    def keep(html: str) -> str:
        aside.append(html)
        return f"\x00{len(aside) - 1}\x00"

    def image(address: str, alt: str) -> str:
        return keep(f'<img src="{escape(address)}" alt="{escape(alt)}">')

    text = _CODE.sub(lambda m: keep(f"<code>{escape(m[2].strip())}</code>"), text)
    text = _HARD_BREAK.sub(lambda _: keep("<br>"), text)
    text = _ESCAPED.sub(lambda m: keep(escape(m[1])), text)
    text = _ADDRESS.sub(lambda m: keep(escape(m[1])), text)
    text = _TAG.sub(lambda m: keep(m[0]), text)
    text = _EMBED.sub(lambda m: image(m[1], m[1]), text)
    text = _WIKI_LINK.sub(lambda m: m[2] or m[1], text)
    text = _IMAGE.sub(lambda m: image(m[2], m[1]), text)
    text = _IMAGE_BY_NAME.sub(lambda m: image(links.get((m[2] or m[1]).lower(), ""), m[1]), text)
    text = _LINK.sub(r"\1", text)
    text = _LINK_BY_NAME.sub(
        lambda m: m[1] if (m[2] or m[1]).lower() in links else m[0],
        text,
    )
    text = _NOTE.sub(r"[\1]", text)
    text = escape(unescape(text), quote=False)
    text = _STRONG.sub(r"<strong>\2</strong>", text)
    text = _EMPHASIS.sub(lambda m: f"<em>{m[1] or m[2]}</em>", text)
    text = _STRUCK_OR_MARKED.sub(r"\2", text)
    while _KEPT.search(text):
        text = _KEPT.sub(lambda m: aside[int(m[1])], text)
    return text
