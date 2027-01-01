import pytest

from reader.domain.search import MATCH_END, MATCH_START, excerpt, read_query, roots_of


@pytest.mark.parametrize(
    ("language", "forms"),
    [
        ("en", "signing signed sign signs"),
        ("en", "party parties"),
        ("en", "make makes making"),
        ("en", "run runs running"),
        ("en", "bus buses"),
        ("fr", "regarder regarde regardait regardaient regardée regardées regardant"),
        ("fr", "cheval chevaux chevals"),
        ("fr", "petit petite petits petites"),
        ("fr", "partir partie parti"),
        ("fr", "Élève eleve élèves"),
        ("de", "schön schon"),
    ],
)
def test_forms_of_one_word_share_a_root(language, forms):
    assert len(set(roots_of(forms.split(), language))) == 1


@pytest.mark.parametrize(
    ("language", "words"),
    [("en", "string strong sting"), ("en", "need ned"), ("fr", "maison mais"), ("fr", "vie vue")],
)
def test_different_words_keep_different_roots(language, words):
    assert len(set(roots_of(words.split(), language))) == len(words.split())


def test_a_question_can_quote_exclude_and_offer_a_choice():
    first, second = read_query('"old lamp" pier -storm or well-known')
    assert first.wanted == [["old", "lamp"], ["pier"]]
    assert first.unwanted == [["storm"]]
    assert second.wanted == [["well", "known"]]
    assert read_query("-storm") == read_query('"*" ( )') == []


def test_an_excerpt_shows_the_densest_part_with_its_matches():
    text = (
        "lamp " + "filler " * 60 + "The old lamps hum, said the keeper of the lamp. " + "end " * 50
    )
    shown = excerpt(text, ["lamp", "keeper"], "en")
    assert shown.count(MATCH_START) == shown.count(MATCH_END) == 3
    assert f"{MATCH_START}lamps{MATCH_END} hum, said the {MATCH_START}keeper{MATCH_END}" in shown
    assert len(shown.split()) <= 33


def test_a_short_passage_is_shown_whole():
    assert excerpt("«\u00a0Un cheval.\u00a0»", ["chevaux"], "fr") == (
        f"«\u00a0Un {MATCH_START}cheval{MATCH_END}.\u00a0»"
    )
