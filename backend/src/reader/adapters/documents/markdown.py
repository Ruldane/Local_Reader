"""Markdown files, Obsidian notes included.

Written as simple HTML first, then read like a web page: one place decides what is kept.
"""

import re
from collections.abc import Callable, Iterator
from html import escape
from pathlib import Path

from reader.adapters.documents.decoding import decode_text
from reader.adapters.documents.markdown_line import Links, render_line, take_links
from reader.adapters.documents.web_page import book_from_markup
from reader.domain.books import ParsedBook

_PROPERTIES = re.compile(r"\A---\n(.*?)\n(?:---|\.\.\.)(?:\n|\Z)", re.DOTALL)
_PROPERTY = re.compile(r"^(title|author|lang|language):[ \t]*(.+)$", re.MULTILINE | re.IGNORECASE)
_COMMENT = re.compile(r"<!--.*?-->|%%.*?%%", re.DOTALL)

_FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})")
_HEADING = re.compile(r"^ {0,3}(#{1,6})(?:[ \t]+(.*?))?(?:[ \t]+#+)?[ \t]*$")
_UNDERLINE = re.compile(r"^ {0,3}(=+|-{2,})[ \t]*$")
_RULE = re.compile(r"^ {0,3}([-*_])(?:[ \t]*\1){2,}[ \t]*$")
_QUOTE = re.compile(r"^ {0,3}> ?")
_CALLOUT = re.compile(r"^\[!([\w-]+)\][+-]?[ \t]*(.*)$")
_ITEM = re.compile(r"^( *)([-*+]|\d{1,9}[.)])(?:[ \t]+|$)")
_TASK = re.compile(r"^\[([ xX])\][ \t]+")
_TABLE_RULE = re.compile(r"^[ \t]*\|?[ \t]*:?-+:?[ \t]*(?:\|[ \t]*:?-+:?[ \t]*)*\|?[ \t]*$")
_CELL_EDGE = re.compile(r"(?<!\\)\|")
_DEEPEST = 12  # quotes and lists inside each other


def parse_markdown(path: Path, fallback_title: str) -> ParsedBook:
    text = decode_text(path.read_bytes())
    about: dict[str, str] = {}
    if properties := _PROPERTIES.match(text):
        fields = _PROPERTY.findall(properties[1])
        about = {name.lower(): value.strip().strip("\"'") for name, value in fields}
        text = text[properties.end() :]
    return book_from_markup(
        to_markup(text),
        title=about.get("title", ""),
        author=about.get("author", ""),
        language=about.get("lang") or about.get("language", ""),
        fallback_title=fallback_title,
    )


def to_markup(text: str) -> str:
    lines, links = take_links(_without_comments(text).expandtabs(4).split("\n"))
    return "\n".join(_blocks(lines, links, 0))


def _without_comments(text: str) -> str:
    """Comments go, except inside code, where they are part of the example."""
    parts = re.split(
        r"(^ {0,3}(?:`{3,}|~{3,}).*?^ {0,3}(?:`{3,}|~{3,})[ \t]*$)", text, flags=re.M | re.S
    )
    return "".join(part if i % 2 else _COMMENT.sub("", part) for i, part in enumerate(parts))


def _blocks(lines: list[str], links: Links, depth: int) -> Iterator[str]:
    at = 0
    while at < len(lines):
        line = lines[at]
        if not line.strip():
            at += 1
        elif fence := _FENCE.match(line):
            end = _end_of_fence(lines, at, fence[1])
            yield _code(lines[at + 1 : end])
            at = end + 1
        elif line.startswith("    "):
            end = _end(lines, at, lambda following: following.startswith("    ") or not following)
            yield _code([each[4:] for each in lines[at:end]])
            at = end
        elif heading := _HEADING.match(line):
            level = len(heading[1])
            yield f"<h{level}>{render_line(heading[2] or '', links)}</h{level}>"
            at += 1
        elif _RULE.match(line):
            yield "<hr>"
            at += 1
        elif depth < _DEEPEST and _QUOTE.match(line):
            end = _end(lines, at, _continues)
            inside = [_QUOTE.sub("", each, count=1) for each in lines[at:end]]
            inside[0] = _callout_title(inside[0])
            yield f"<blockquote>{''.join(_blocks(inside, links, depth + 1))}</blockquote>"
            at = end
        elif depth < _DEEPEST and (item := _ITEM.match(line)):
            end = _end_of_item(lines, at, item)
            inside = _inside_item(lines[at:end], item)
            yield f"<li>{''.join(_blocks(inside, links, depth + 1))}</li>"
            at = end
        elif "|" in line and at + 1 < len(lines) and _is_table_rule(lines[at + 1]):
            end = _end(lines, at + 2, lambda following: "|" in following)
            yield from (_row(each, links) for each in (line, *lines[at + 2 : end]))
            at = end
        else:
            end = _end(lines, at + 1, _continues_paragraph)
            is_title = end < len(lines) and _UNDERLINE.match(lines[end])
            tag = ("h1" if "=" in lines[end] else "h2") if is_title else "p"
            yield f"<{tag}>{render_line(chr(10).join(lines[at:end]), links)}</{tag}>"
            at = end + 1 if is_title else end


def _end(lines: list[str], start: int, goes_on: Callable[[str], bool]) -> int:
    at = start
    while at < len(lines) and goes_on(lines[at]):
        at += 1
    return at


def _continues(line: str) -> bool:
    """A quote or an item also takes the next plain line, as Markdown allows."""
    return bool(_QUOTE.match(line)) or _continues_paragraph(line)


def _continues_paragraph(line: str) -> bool:
    opens_something = _FENCE, _HEADING, _UNDERLINE, _RULE, _QUOTE, _ITEM
    return bool(line.strip()) and not any(pattern.match(line) for pattern in opens_something)


def _is_table_rule(line: str) -> bool:
    return "|" in line and bool(_TABLE_RULE.match(line))


def _end_of_fence(lines: list[str], start: int, fence: str) -> int:
    closing = re.compile(rf"^ {{0,3}}{re.escape(fence[0])}{{{len(fence)},}}[ \t]*$")
    return _end(lines, start + 1, lambda line: not closing.match(line))


def _end_of_item(lines: list[str], start: int, item: re.Match[str]) -> int:
    """An item holds its own lines, and every indented line below, blank ones in between."""
    edge = len(item[1]) + 2
    at = start + 1
    while at < len(lines):
        line = lines[at]
        if line.strip():
            indent = len(line) - len(line.lstrip())
            is_plain_next_line = bool(lines[at - 1].strip()) and _continues_paragraph(line)
            if indent < edge and not is_plain_next_line:
                break
        at += 1
    while not lines[at - 1].strip():
        at -= 1
    return at


def _inside_item(lines: list[str], item: re.Match[str]) -> list[str]:
    first = _TASK.sub(lambda box: "☐ " if box[1] == " " else "☑ ", lines[0][item.end() :])
    below = [line for line in lines[1:] if line.strip()]
    indent = min((len(line) - len(line.lstrip()) for line in below), default=0)
    return [first, *(line[min(indent, item.end()) :] for line in lines[1:])]


def _callout_title(line: str) -> str:
    """Obsidian writes `[!warning] Read this` on the first line of a colored box."""
    callout = _CALLOUT.match(line)
    return f"**{callout[2] or callout[1].capitalize()}**\n" if callout else line


def _code(lines: list[str]) -> str:
    return f"<pre>{escape(chr(10).join(lines).strip(chr(10)))}</pre>"


def _row(line: str, links: Links) -> str:
    cells = _CELL_EDGE.split(line.strip().removeprefix("|").removesuffix("|"))
    return (
        "<tr>" + "".join(f"<td>{render_line(cell.strip(), links)}</td>" for cell in cells) + "</tr>"
    )
