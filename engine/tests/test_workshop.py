import os
from time import monotonic, sleep

import pytest

from engine.workshop import JobFailed, Workshop


@pytest.fixture
def workshop():
    opened = Workshop(idle=0.5, longest=3)
    yield opened
    opened.close()


def test_the_same_process_does_every_job_then_leaves(workshop):
    first = workshop.do(os.getpid)
    assert first == workshop.do(os.getpid) != os.getpid()
    until = monotonic() + 5
    while workshop.is_open and monotonic() < until:
        sleep(0.05)
    assert not workshop.is_open, "an idle workshop must give its memory back"
    assert workshop.do(os.getpid) != first


def test_a_failure_is_told_and_the_next_job_works(workshop):
    with pytest.raises(JobFailed, match="ValueError"):
        workshop.do(int, "not a number")
    assert workshop.do(int, "7") == 7


def test_a_crash_and_an_endless_job_do_not_block_the_next_one(workshop):
    with pytest.raises(JobFailed):
        workshop.do(os._exit, 1)
    with pytest.raises(JobFailed):
        workshop.do(sleep, 30)
    assert workshop.do(int, "7") == 7
