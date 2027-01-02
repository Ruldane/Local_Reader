"""Finding the whole chapter around a section, in the many ways books are laid out."""

import pytest

from reader.domain.coverage import Channel
from reader.domain.library import ChapterRecord, WordRange
from reader.domain.whole_chapter import pick_chapter, say_share, share_read, units_around

WORDS = 400


def book(*titles: str) -> list[ChapterRecord]:
    """Two spaces before a title mean one level deeper. A "+" means a page with only a title."""
    made: list[ChapterRecord] = []
    for number, line in enumerate(titles):
        title = line.strip().removeprefix("+")
        words = 3 if line.strip().startswith("+") else WORDS
        first = made[-1].first_word + made[-1].word_count if made else 0
        level = (len(line) - len(line.lstrip())) // 2
        made.append(ChapterRecord(number, title, number, number, first, words, level))
    return made


def chapter_around(chapters: list[ChapterRecord], title: str) -> list[str]:
    place = next(c.number for c in chapters if c.title == title)
    total = sum(c.word_count for c in chapters)
    unit = pick_chapter(units_around(chapters, place), total)
    return [section.title for section in unit.sections]


TECHNICAL = book(
    "Preface", "+I. Foundations", "  1. Salt", "    What is salt?", "      Sea salt", "    Uses",
    "  2. Water", "    Rain", "+II. Practice", "  3. Fire", "    Wood", "Bibliography", "Index",
)  # fmt: skip


@pytest.mark.parametrize("place", ["1. Salt", "What is salt?", "Sea salt", "Uses"])
def test_sections_are_found_from_the_nesting(place):
    found = chapter_around(TECHNICAL, place)
    assert found == ["1. Salt", "What is salt?", "Sea salt", "Uses"]


def test_the_last_chapter_does_not_swallow_the_end_of_the_book():
    assert chapter_around(TECHNICAL, "Wood") == ["3. Fire", "Wood"]
    assert chapter_around(TECHNICAL, "Index") == ["Index"]


def test_a_page_with_only_the_name_of_a_part_means_what_follows():
    assert chapter_around(TECHNICAL, "I. Foundations")[0] == "1. Salt"
    beside = book("+I. Foundations", "1. Salt", "  Uses", "+II. Practice", "2. Fire")
    assert chapter_around(beside, "I. Foundations") == ["1. Salt", "Uses"]
    assert chapter_around(beside, "II. Practice") == ["2. Fire"]


def test_every_size_is_offered_from_the_smallest():
    units = units_around(TECHNICAL, 4)
    assert [u.title for u in units] == ["Sea salt", "What is salt?", "1. Salt", "I. Foundations"]


@pytest.mark.parametrize(
    "titles",
    [
        ["Chapter 1", "Chapter 2", "Chapter 3", "Epilogue"],
        ["Chapter One", "Chapter Two", "Chapter Three"],
        ["The storm", "The harbor", "The lamp"],
        ["Chapitre 1", "Chapitre 2"],
        ["1", "2", "3", "Acknowledgments"],
        ["10 ways to rest", "My garden", "3 bad ideas", "A letter"],
        ["Monday", "Tuesday 4", "5 letters", "Friday"],
    ],
)
def test_chapters_side_by_side_stand_alone(titles):
    for title in titles:
        assert chapter_around(book(*titles), title) == [title]


def test_a_novel_in_parts_gives_its_chapters():
    novel = book("+Part One", "  The storm", "  The harbor", "+Part Two", "  The lamp", "  Home")
    assert chapter_around(novel, "The harbor") == ["The harbor"]


def test_sections_listed_beside_their_chapter_are_put_under_it():
    flat = book(
        "Preface", "Chapter 1. Salt", "Uses", "Summary", "Chapter 2. Water", "Rain", "Conclusion",
        "Chapter 3. Fire", "Wood", "About the author",
    )  # fmt: skip
    assert chapter_around(flat, "Summary") == ["Chapter 1. Salt", "Uses", "Summary"]
    assert chapter_around(flat, "Conclusion") == ["Chapter 2. Water", "Rain", "Conclusion"]
    assert chapter_around(flat, "Wood") == ["Chapter 3. Fire", "Wood"]
    assert chapter_around(flat, "Preface") == ["Preface"]
    assert chapter_around(flat, "About the author") == ["About the author"]


def test_flat_sections_inside_parts_are_put_under_their_chapter():
    parts = book(
        "+Part I", "  1. Salt", "  Uses", "  2. Water", "  Rain", "+Part II", "  3. Fire", "  Wood"
    )
    assert chapter_around(parts, "Rain") == ["2. Water", "Rain"]
    assert chapter_around(parts, "Uses") == ["1. Salt", "Uses"]


def test_numbered_sections_belong_to_their_chapter():
    nested = book("1 Salt", "  1.1 Uses", "  1.2 Trade", "2 Water", "  2.1 Rain")
    assert chapter_around(nested, "1.2 Trade") == ["1 Salt", "1.1 Uses", "1.2 Trade"]
    flat = book("1 Salt", "1.1 Uses", "2 Water", "2.1 Rain")
    assert chapter_around(flat, "1.1 Uses") == ["1 Salt", "1.1 Uses"]
    assert chapter_around(flat, "2.1 Rain") == ["2 Water", "2.1 Rain"]


def test_a_title_around_the_whole_book_is_not_a_chapter():
    wrapped = book("The Salt Book", "  The sea", "  The mine", "  The table")
    assert chapter_around(wrapped, "The mine") == ["The mine"]


def test_what_was_seen_and_heard_counts_once():
    chapters = book("One", "Two")
    ranges = [
        WordRange(Channel.EYES, 0, 200),
        WordRange(Channel.EYES, 300, 500),
        WordRange(Channel.VOICE, 100, 320),
    ]
    assert share_read(chapters[:1], ranges) == 1
    assert share_read(chapters, ranges) == 500 / 800
    assert [say_share(s) for s in (0, 0.42, 1)] == ["not read yet", "42% read", "read"]
