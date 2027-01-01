from reader.domain.books import BlockKind
from reader.domain.page_text import Line, measure_print, read_page, remove_running_lines

P, H, ITEM = BlockKind.PARAGRAPH, BlockKind.HEADING, BlockKind.ITEM


def read(lines: list[Line]) -> list[tuple[BlockKind, str]]:
    return [(b.kind, b.text) for b in read_page(lines, measure_print([lines]), 1)]


def printed(*lines: tuple[str, float, float]) -> list[Line]:
    """Each line with its size, and its distance to the line above."""
    top, page = 800.0, []
    for text, size, gap in lines:
        top -= gap
        page.append(Line(text, top, size))
    return page


def test_running_headers_and_page_numbers_disappear():
    pages = [
        [Line(f"{n} THE LAST FERRY"), Line(f"Body of page {n} says hello."), Line(f"{n}")]
        for n in range(1, 7)
    ]
    assert remove_running_lines(pages)[2] == [Line("Body of page 3 says hello.")]


def test_lines_join_and_cut_words_are_mended():
    lines = [
        "Mara walked along the quay and she remem-",
        "bered the letter that waited on the table.",
        "It was late.",
        "The clerk had already closed the small green",
        "window.",
    ]
    assert read([Line(text) for text in lines]) == [
        (P, "Mara walked along the quay and she remembered the letter that waited on the table. "
            "It was late."),
        (P, "The clerk had already closed the small green window."),
    ]  # fmt: skip


def test_large_print_is_a_title_and_bullets_are_a_list():
    lines = printed(
        ("Harbour lights and what", 30, 0),
        ("they cost", 30, 34),
        ("What was measured", 20, 50),
        ("The old lamps used four times more power", 12, 30),
        ("than the new ones, which hum", 12, 15),
        ("\u2022 Power at dusk", 12, 18),
        ("\u2022 Cost of one night, for a pier that is", 12, 18),
        ("longer than the others", 12, 15),
    )
    assert read(lines) == [
        (H, "Harbour lights and what they cost"),
        (H, "What was measured"),
        (P, "The old lamps used four times more power than the new ones, which hum"),
        (ITEM, "Power at dusk"),
        (ITEM, "Cost of one night, for a pier that is longer than the others"),
    ]


def test_a_gap_parts_two_paragraphs_but_never_a_sentence():
    lines = printed(
        ("The sea was calm that evening, she said", 12, 0),
        ("and the boats were all home", 12, 15),
        ("Nobody spoke on the long way back to the", 12, 25),
        ("harbour", 12, 60),
        ("office.", 12, 15),
    )
    assert read(lines) == [
        (P, "The sea was calm that evening, she said and the boats were all home"),
        (P, "Nobody spoke on the long way back to the harbour office."),
    ]


def test_a_large_first_letter_is_not_a_title():
    lines = printed(("T", 40, 0), ("he lamp was lit, and the long night began", 12, 0))
    assert read(lines) == [(P, "T he lamp was lit, and the long night began")]
