from reader.domain.books import Block, BlockKind
from reader.domain.headings import chapter_starts, find_title, gather_short_parts

P, H = BlockKind.PARAGRAPH, BlockKind.HEADING


def text(words: int) -> Block:
    return Block(P, "word " * words)


def title(name: str, level: int = 1) -> Block:
    return Block(H, name, level=level)


def test_a_chapter_starts_at_its_title_and_not_at_the_top_of_its_page():
    blocks = [
        Block(P, "The end of the chapter before.", page=2),
        Block(H, "2. The  Harbor Log", level=1, page=2),
        Block(H, "Teller", level=1, page=3),
    ]
    assert find_title(blocks, "The Harbor log", 0) == 1
    assert find_title(blocks, "Teller", 0) == 0


def test_a_short_note_is_read_in_one_piece():
    blocks = [title("Note"), text(30), title("One", 2), text(40), title("Two", 2), text(20)]
    assert chapter_starts(blocks) == [(0, "Note")]


def test_long_chapters_stay_apart_and_short_front_pages_share_one():
    blocks = [title("Cover"), text(5), title("Rights"), text(90), title("One"), text(3000)]
    blocks += [title("Two"), text(900), title("Thanks"), text(40)]
    assert chapter_starts(blocks) == [(0, "Cover"), (4, "One"), (6, "Two"), (8, "Thanks")]


def test_a_title_alone_joins_what_follows():
    blocks = [title("Report"), title("Why", 2), text(900), title("How", 2), text(900)]
    assert gather_short_parts(blocks, [(0, "Report"), (1, "Why"), (3, "How")]) == [
        (0, "Why"),
        (3, "How"),
    ]
