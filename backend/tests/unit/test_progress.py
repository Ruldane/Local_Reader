from uuid import uuid4

import pytest

from reader.domain.anchors import Anchor
from reader.domain.progress import ProgressWrite, StaleProgress, accept_write


def test_the_first_write_creates_revision_one():
    saved = accept_write(None, ProgressWrite(Anchor(8), uuid4(), 0))
    assert (saved.anchor, saved.revision) == (Anchor(8), 1)


def test_going_back_is_saved_like_going_forward():
    saved = accept_write(None, ProgressWrite(Anchor(10), uuid4(), 0))
    assert accept_write(saved, ProgressWrite(Anchor(7), uuid4(), 1)).anchor == Anchor(7)


def test_a_retry_after_a_lost_reply_changes_nothing():
    write = ProgressWrite(Anchor(8), uuid4(), 0)
    saved = accept_write(None, write)
    assert accept_write(saved, write) is saved


def test_an_old_window_cannot_erase_a_newer_place():
    first = accept_write(None, ProgressWrite(Anchor(8), uuid4(), 0))
    second = accept_write(first, ProgressWrite(Anchor(9), uuid4(), 1))
    with pytest.raises(StaleProgress) as refusal:
        accept_write(second, ProgressWrite(Anchor(2), uuid4(), 1))
    assert refusal.value.current == second
