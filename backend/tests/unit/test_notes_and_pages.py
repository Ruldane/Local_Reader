"""Markdown, HTML and Word files."""

import base64
import io
import zipfile

import books
import pytest

from reader.adapters.documents import parse_book
from reader.domain.books import Block, BlockKind, BookFormat, Mark, MarkStyle
from reader.domain.errors import UnsupportedBook

P, Q, ITEM, CODE = BlockKind.PARAGRAPH, BlockKind.QUOTE, BlockKind.ITEM, BlockKind.CODE


@pytest.fixture
def parse(tmp_path):
    def run(content: str | bytes, book_format: BookFormat = BookFormat.MARKDOWN):
        file = tmp_path / "upload"
        file.write_bytes(content if isinstance(content, bytes) else content.encode())
        return parse_book(file, book_format, "Fallback")

    return run


def shape(book):
    return [(b.kind, b.text) for c in book.chapters for b in c.blocks]


def test_markdown_title_properties_and_chapters(parse):
    text = "Some words. " * 200
    book = parse(
        '---\ntitle: "How Queues Fail"\nauthor: Me\nlang: en\ntags: [a]\n---\n'
        f"# Queues\n\n{text}\n\n## Retries\n\n{text}\n\nTimeouts\n--------\n\n{text}\n"
    )
    assert (book.title, book.author, book.language) == ("How Queues Fail", "Me", "en")
    assert [c.title for c in book.chapters] == ["Queues", "Retries", "Timeouts"]


def test_a_lone_heading_names_the_document(parse):
    assert parse("# My Notes\n\nOne.\n\n## A\n\nTwo.").title == "My Notes"
    assert parse("Just words.").title == "Fallback"


def test_markdown_blocks(parse):
    book = parse(
        "Some text on\ntwo lines.\n\n"
        "- one\n- two\n  goes on\n  1. inside\n\n- [x] finished\n- [ ] open\n\n"
        "> quoted\nstill quoted\n\n"
        "> [!warning] Mind the gap\n> Inside the box.\n\n"
        "```python\nif a < b:\n    # not a heading\n    run()\n```\n\n"
        "| Name | Size |\n|---|---:|\n| a | 1 |\n\n***\n\nEnd."
    )
    assert shape(book) == [
        (P, "Some text on two lines."),
        (ITEM, "one"),
        (ITEM, "two goes on"),
        (ITEM, "inside"),
        (ITEM, "☑ finished"),
        (ITEM, "☐ open"),
        (Q, "quoted still quoted"),
        (Q, "Mind the gap Inside the box."),
        (CODE, "if a < b:\n    # not a heading\n    run()"),
        (P, "Name  Size"),
        (P, "a  1"),
        (BlockKind.DIVIDER, ""),
        (P, "End."),
    ]


def test_markdown_inside_a_line(parse):
    line = (
        "A **bold** and *soft* word, `x*y*z`, snake_case_name, 2 * 3 * 4, \\*stars\\*, "
        "[a link](https://x.y/a_(b)), [by name][doc], [[Page|an alias]], [[Page]], ==kept==, "
        "List<String>, a < b, ~~old~~ &amp; done[^1].\n\n[doc]: https://x.y\n[^1]: A footnote."
    )
    book = parse(line)
    text = book.chapters[0].blocks[0].text
    assert text == (
        "A bold and soft word, x*y*z, snake_case_name, 2 * 3 * 4, *stars*, a link, by name, "
        "an alias, Page, kept, List<String>, a < b, old & done[1]."
    )
    assert book.chapters[0].blocks[0].marks == (
        Mark(2, 6, MarkStyle.STRONG),
        Mark(11, 15, MarkStyle.EMPHASIS),
    )
    assert book.chapters[0].blocks[1].text == "[1] A footnote."


def test_markdown_comments_go_and_code_keeps_them(parse):
    book = parse("Seen.%% hidden %% <!-- hidden -->\n\n```html\n<!-- shown -->\n```\n")
    assert shape(book) == [(P, "Seen."), (CODE, "<!-- shown -->")]


def test_pictures_elsewhere_are_named_and_never_fetched(parse):
    picture = base64.b64encode(books.PNG).decode()
    book = parse(
        f"![A chart](https://x.y/z.png)\n\n![[plan.png]]\n\n![Here](data:image/png;base64,{picture})"
    )
    kinds = [b.kind for b in book.chapters[0].blocks]
    assert kinds == [P, P, BlockKind.IMAGE]
    assert book.chapters[0].blocks[0].text == "[Image: A chart]"
    assert book.chapters[0].blocks[2].asset == book.assets[0].name


@pytest.mark.parametrize("nested", [">" * 3_000 + " deep", "- " * 3_000 + "deep", "*" * 20_000])
def test_strange_markdown_does_not_break_the_reader(parse, nested):
    parse(nested + "\n\nEnd.")


def test_a_short_table_row_is_one_line_and_a_page_laid_out_in_a_table_is_not(parse):
    row = "<table><tr><td><p><b>Lamp</b></p></td><td><p>95 watts</p></td></tr></table>"
    page = f"<table><tr><td><p>{'Long text. ' * 20}</p><p>More.</p></td></tr></table>"
    blocks = parse(f"<body>{row}{page}</body>", BookFormat.WEB_PAGE).chapters[0].blocks
    assert blocks[0] == Block(P, "Lamp  95 watts", (Mark(0, 4, MarkStyle.STRONG),))
    assert [len(b.text) for b in blocks[1:]] == [219, 5]


def test_web_page_without_its_menus_and_scripts(parse):
    book = parse(
        b"<!doctype html><html lang=fr><head><meta charset='iso-8859-1'>"
        b"<title>Caf\xe9 &amp; co</title>"
        b"<meta name=author content='A. Writer'><script>alert(1)</script>"
        b"<body><nav>Home Menu</nav><h1>Le caf\xe9</h1><p>Un <b>bon</b> caf\xe9.</p>"
        b"<h2>Un</h2><p>a</p><h2>Deux</h2><p onclick='x()'>b</p>"
        b"<footer>Legal</footer></body></html>",
        BookFormat.WEB_PAGE,
    )
    assert (book.title, book.author, book.language) == ("Café & co", "A. Writer", "fr")
    assert [c.title for c in book.chapters] == ["Le café"]
    assert not {"Home", "Legal", "alert"} & set(str(book.chapters).replace("'", " ").split())


def word(body: str, extra: dict[str, str | bytes] | None = None) -> bytes:
    w = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'
    styles = "".join(
        f'<w:style w:styleId="{key}"><w:name w:val="{name}"/>{more}</w:style>'
        for key, name, more in (
            ("Titre", "Title", ""),
            ("Titre1", "heading 1", ""),
            ("Mine", "My Chapter", '<w:basedOn w:val="Titre1"/>'),
            ("Citation", "Quote", ""),
        )
    )
    files: dict[str, str | bytes] = {
        "word/document.xml": f"""<w:document {w}
            xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"
            xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"
            ><w:body>{body}</w:body></w:document>""",
        "word/styles.xml": f"<w:styles {w}>{styles}</w:styles>",
        "docProps/core.xml": """<c xmlns:dc="http://purl.org/dc/elements/1.1/">
            <dc:title>Draft v2 final</dc:title><dc:creator>A. Writer</dc:creator></c>""",
        **(extra or {}),
    }
    content = io.BytesIO()
    with zipfile.ZipFile(content, "w") as archive:
        for name, data in files.items():
            archive.writestr(name, data)
    return content.getvalue()


def line(text: str, style: str = "", look: str = "") -> str:
    about = f'<w:pPr><w:pStyle w:val="{style}"/></w:pPr>' if style else ""
    return f"<w:p>{about}<w:r><w:rPr>{look}</w:rPr><w:t>{text}</w:t></w:r></w:p>"


def test_word_reads_headings_lists_quotes_tables_and_emphasis(parse):
    bold = "<w:r><w:rPr><w:b/></w:rPr><w:t xml:space='preserve'>{}</w:t></w:r>"
    book = parse(
        word(
            line("The Report", "Titre") + line("Start", "Titre1")
            + f"<w:p><w:r><w:t xml:space='preserve'>It is </w:t></w:r>{bold.format('very ')}"
            + f"{bold.format('clear')}<w:del><w:r><w:delText>gone</w:delText></w:r></w:del></w:p>"
            + line("End", "Mine") + line("Said.", "Citation")
            + "<w:p><w:pPr><w:numPr/></w:pPr><w:r><w:t>point</w:t></w:r></w:p>"
            + f"<w:tbl><w:tr><w:tc>{line('a')}</w:tc><w:tc>{line('b')}</w:tc></w:tr></w:tbl>"
        ),
        BookFormat.WORD,
    )  # fmt: skip
    assert (book.title, book.author) == ("The Report", "A. Writer")
    assert [c.title for c in book.chapters] == ["Start"]
    assert book.chapters[0].blocks[2] == Block(
        P, "It is very clear", (Mark(6, 16, MarkStyle.STRONG),)
    )
    assert shape(book)[4:] == [(Q, "Said."), (ITEM, "point"), (P, "a  b")]


def test_word_keeps_its_own_pictures_only(parse):
    links = """<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
        <Relationship Id="in" Target="media/one.png"/>
        <Relationship Id="out" Target="https://x.y/z.png" TargetMode="External"/></Relationships>"""
    pictures = (
        '<w:p><w:r><w:drawing><a:blip r:embed="in"/><a:blip r:embed="out"/></w:drawing></w:r></w:p>'
    )
    files: dict[str, str | bytes] = {
        "word/_rels/document.xml.rels": links,
        "word/media/one.png": books.PNG,
    }
    book = parse(word(line("Look.") + pictures, files), BookFormat.WORD)
    assert [b.kind for b in book.chapters[0].blocks] == [P, BlockKind.IMAGE]
    assert book.title == "Draft v2 final"


@pytest.mark.parametrize(
    ("content", "book_format"),
    [
        (b"not a zip", BookFormat.WORD),
        (books.epub(), BookFormat.WORD),
        (b"   \n", BookFormat.MARKDOWN),
        (b"\x89PNG\x00\x00", BookFormat.MARKDOWN),
        (b"<html><script>alert(1)</script></html>", BookFormat.WEB_PAGE),
    ],
)
def test_what_cannot_be_read_is_refused_clearly(parse, content, book_format):
    with pytest.raises(UnsupportedBook):
        parse(content, book_format)
