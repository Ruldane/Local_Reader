import pytest

from reader.domain.anchors import Anchor, Span, merge_spans, slice_block
from reader.domain.errors import InvalidRequest


def span(a: int, b: int, c: int, d: int) -> Span:
    return Span(Anchor(a, b), Anchor(c, d))


def test_a_passage_must_end_after_it_starts():
    with pytest.raises(InvalidRequest):
        span(3, 5, 3, 5)


def test_passages_that_overlap_or_touch_become_one():
    spans = [span(5, 0, 7, 0), span(0, 0, 2, 4), span(2, 4, 3, 0), span(6, 0, 9, 1)]
    assert merge_spans(spans) == [span(0, 0, 3, 0), span(5, 0, 9, 1)]


def test_a_skipped_passage_stays_skipped():
    assert len(merge_spans([span(10, 0, 13, 0), span(18, 0, 21, 0)])) == 2


def test_slicing_counts_emoji_as_one_character():
    assert slice_block("a📚bc", 4, span(4, 1, 4, 3)) == "📚b"
    assert slice_block("whole", 5, span(4, 1, 6, 3)) == "whole"
    assert slice_block("outside", 9, span(4, 1, 6, 3)) == ""
