from dataclasses import replace

from reader.domain.material import (
    Material,
    Source,
    Stretch,
    cut_in_parts,
    summary_length,
    write_material,
)
from reader.domain.summary import Name, Part, Point, Quote, Recall, Summary, Weight, check_summary
from reader.domain.written_note import write_summary_note

MATERIAL = Material(
    "The Bee Year",
    "A. Keeper",
    "en",
    (
        Stretch(
            "Spring",
            "from 40% to the end",
            (
                Source("s1", "Anna opens the hive in April and counts 12 frames.", 4),
                Source("s2", "“Do not wait for May,” said Anna. The queen is old.", 5),
            ),
        ),
        Stretch("Summer", "from the start to 10%", (Source("s3", "No bee had left."),), 300),
    ),
)
SUMMARY = Summary(
    kind="story",
    gist=(Point("Anna finds 12 frames and an old queen.", ("s1", "s2")),),
    parts=(Part("The queen is the problem", (Point("The queen is old.", ("s2",)),)),),
    names=(Name("Anna", "opens the hive in April.", ("s1",)),),
    quotes=(Quote('"Do not wait for May,"', "s2"),),
    open_questions=(),
    recall=(),
    leaves_off=Point("No bee has left yet.", ("s3",)),
)
BASE = """---
title: "T"
---

# T

## Key sentences

Extracts.

## Highlights

> Honey.
"""


def problems(**changes) -> list[tuple[Weight, str]]:
    found = check_summary(replace(SUMMARY, **changes), MATERIAL)
    return [(problem.weight, problem.text) for problem in found]


def test_a_faithful_summary_passes():
    assert problems() == []


def test_a_source_nobody_read_is_refused():
    [(weight, text)] = problems(leaves_off=Point("Something else.", ("s9",)))
    assert weight is Weight.BLOCKING
    assert "s9" in text


def test_a_sentence_without_source_is_refused():
    assert problems(leaves_off=Point("Trust me.", ()))[0][0] is Weight.BLOCKING


def test_a_quote_must_be_word_for_word():
    [(weight, text)] = problems(quotes=(Quote("Do not wait for June", "s2"),))
    assert weight is Weight.BLOCKING
    assert "word for word" in text


def test_an_invented_number_and_an_unread_name_are_doubts():
    found = problems(open_questions=(Point("Will Anna give 15 frames to Boris?", ("s1",)),))
    assert [weight for weight, _ in found] == [Weight.DOUBT, Weight.DOUBT]
    assert "15" in found[0][1]
    assert "boris" in found[1][1]


def test_names_are_not_compared_across_languages():
    french = replace(MATERIAL, language="fr")
    summary = replace(SUMMARY, leaves_off=Point("Nobody left for London.", ("s3",)))
    assert check_summary(summary, french) == []


def test_a_long_stretch_left_out_is_told():
    long = Stretch("Autumn", "all of it", (Source("s4", "honey " * 200),))
    material = replace(MATERIAL, stretches=(*MATERIAL.stretches, long))
    [problem] = check_summary(SUMMARY, material)
    assert problem.weight is Weight.DOUBT
    assert "Autumn" in problem.text


def test_the_writer_sees_gaps_but_never_what_was_skipped():
    text = write_material(MATERIAL)
    assert "[About 300 words were not read here.]" in text
    assert "[s1, page 4] Anna opens" in text
    assert "## Spring (from 40% to the end)" in text


def test_names_of_settings_stay_readable():
    point = Point("Set `scale_factor` to 1, not [[x]].", ("s1",))
    note = write_summary_note(BASE, replace(SUMMARY, gist=(point,)), MATERIAL, "Claude", [])
    assert "Set `scale_factor` to 1, not \\[\\[x\\]\\]." in note


def test_parts_lose_nothing():
    text = write_material(MATERIAL)
    parts = cut_in_parts(text, 120)
    assert len(parts) > 1
    assert "".join(parts) == text


def test_the_note_keeps_the_highlights_and_replaces_the_extracts():
    recall = (Recall("Why act in April?", "The queen is old \u2014 [[link]].", ("s2",)),)
    note = write_summary_note(
        BASE, replace(SUMMARY, recall=recall), MATERIAL, "Claude", ["One doubt"]
    )
    assert 'written_by: "Claude"\n---' in note
    assert "## In short\n\nAnna finds 12 frames" in note
    assert "### The queen is the problem\n\n*Spring, page 5*" in note
    assert "> [!question]- Why act in April?\n> The queen is old, \\[\\[link\\]\\]." in note
    assert "## To check in the book\n\n* One doubt" in note
    assert "Extracts." not in note
    assert note.endswith("## Highlights\n\n> Honey.\n")
    assert "No bee has left yet." not in note  # kept for the next summary only


def test_a_few_lines_for_many_pages_are_sent_back():
    long = replace(
        MATERIAL,
        stretches=(Stretch("One", "all of it", (Source("s1", "The bees left. " * 250),)),),
    )
    point = Point("The bees left.", ("s1",))
    short = replace(SUMMARY, gist=(point,), parts=(Part("They left", (point,)),), names=(),
                    quotes=(), open_questions=(), recall=(), leaves_off=point)  # fmt: skip
    assert [p.weight for p in check_summary(short, long)] == [Weight.STYLE]


def test_the_length_grows_with_the_reading():
    assert [summary_length(words) for words in (100, 750, 6_000, 50_000)] == [80, 338, 1_650, 3_000]


def test_a_part_names_its_sections_in_order_without_those_cited_in_passing():
    lines = tuple(Source(f"w{i}", "Snow fell.") for i in range(4))
    material = replace(
        MATERIAL, stretches=(*MATERIAL.stretches, Stretch("Winter", "all of it", lines))
    )
    wide = Point("Snow fell.", ("w0", "w1", "w2", "w3", "s1", "s2", "s3"))
    summary = replace(SUMMARY, parts=(Part("Snow", (wide,)),))
    note = write_summary_note(BASE, summary, material, "Claude Code", [])
    assert "*Spring, Winter, pages 4 to 5*" in note
