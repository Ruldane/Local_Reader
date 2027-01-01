from reader.domain.anchors import Anchor, Span
from reader.domain.coverage import Channel, Passage, was_read

PAGE = Span(Anchor(0), Anchor(4))


def test_flipping_a_page_is_not_reading_it():
    assert not was_read(250, Passage(PAGE, Channel.EYES, seconds=2))
    assert was_read(250, Passage(PAGE, Channel.EYES, seconds=40))


def test_what_the_voice_spoke_always_counts():
    assert was_read(250, Passage(PAGE, Channel.VOICE, seconds=1))
