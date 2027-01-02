from datetime import date

from reader.domain.key_sentences import pick_key_sentences, split_sentences
from reader.domain.session_note import (
    CoveredSection,
    KeptPassage,
    NoteContent,
    describe_pages,
    note_file_name,
    write_note,
)


def content(**changes) -> NoteContent:
    values = {
        "book_title": 'The "Last" Ferry: a tale',
        "author": "A. Writer",
        "language": "en",
        "session_number": 2,
        "day": date(2027, 1, 1),
        "minutes": 38,
        "sections": [CoveredSection("Dusk", ("The clerk remembers.",))],
        "highlights": [KeptPassage("Dusk", "See [[secret]] <b>now</b>", "Ask why")],
    }
    return NoteContent(**{**values, **changes})


def test_abbreviations_do_not_end_a_sentence():
    assert split_sentences("Mr. Hale left. “Gone?” she asked. Yes.") == [
        "Mr. Hale left.",
        "“Gone?” she asked.",
        "Yes.",
    ]


def test_a_title_never_sticks_to_the_sentence_below_it():
    assert split_sentences("The Ticket Window\nMara closed it.") == [
        "The Ticket Window",
        "Mara closed it.",
    ]


def test_every_section_keeps_a_sentence_and_repeats_are_dropped():
    repeated = "The harbor log lists a second departure for the last ferry."
    first = f"{repeated} {repeated} Nobody had signed the entry beside that later time."
    second = "The watchman kept a private notebook under the lamp in his cabin."
    picked = pick_key_sentences([first, second], per_section=2)
    assert picked[0].count(repeated) == 1
    assert picked[1] == [second]


def test_pages_that_were_skipped_are_not_claimed():
    assert describe_pages([10, 11, 12, 18, 19, 11]) == "pages 10 to 12, 18 to 19"
    assert describe_pages([7]) == "page 7"


def test_a_note_ends_with_what_the_reader_marked_and_neutralizes_markup():
    note = write_note(content())
    assert "### Dusk\n\n* The clerk remembers." in note
    assert note.endswith("**My note.** Ask why\n")
    assert 'book: "The \\"Last\\" Ferry: a tale"' in note
    assert "[[secret]]" not in note
    assert "**My note.** Ask why" in note


def test_a_foreign_book_gets_no_untranslated_sentences():
    note = write_note(content(language="fr"))
    assert "The clerk remembers." not in note
    assert "its translation is not installed" in note
    assert "*Dusk*" in note  # what was read is still named


def test_file_names_are_safe_on_windows_and_in_obsidian():
    assert note_file_name(content()) == "2027-01-01 The Last Ferry a tale session 2.md"
