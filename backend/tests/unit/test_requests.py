from reader.domain.requests import check_translation, cut_in_batches
from reader.domain.writers import WRITERS, find_writer, summary_estimate, translation_price


def test_batches_cover_every_sentence_once():
    sentences = ["word " * 500] * 5
    batches = cut_in_batches(sentences)
    assert [number for batch in batches for number in batch] == [0, 1, 2, 3, 4]
    assert len(batches) == 3
    assert cut_in_batches([]) == []


def test_a_translation_keeps_code_and_length():
    source = ["Run `npm start` now.", "A long sentence that says many useful things about bees."]
    source[1] += " It goes on."
    assert check_translation(source, {1: "Lancez `npm start`.", 2: "Une longue phrase " * 4}) == []
    found = check_translation(source, {1: "Lancez-le.", 2: "Non.", 7: "Quoi ?"})
    assert "`npm start`" in found[0]
    assert "strange length" in found[1]
    assert "no sentence 7" in found[2]


def test_only_online_writers_cost_something():
    for writer in WRITERS.values():
        assert (summary_estimate(writer, 30_000) > 0) == writer.is_online
        assert (translation_price(writer) > 0) == writer.is_online
    opus = find_writer("claude-opus-5-6")
    assert 0.1 < summary_estimate(opus, 30_000) < 0.3
