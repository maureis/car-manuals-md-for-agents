"""Printed line break or plain wrap: a wrapped line keeps the space after its last word."""

import pymupdf

from kb.layout import Line, Span
from kb.render import _hard_break


def line(text, ends, y=0):
    return Line(pymupdf.Rect(50, y, 270, y + 10), [Span(50, text)], 1, room=0.0, ends=ends)


NEXT = line("Doing so may damage the vehicle,", False, 11)


def test_break_after_a_full_line():
    assert _hard_break(line("Do not spill fuel during refueling.", True), NEXT)


def test_a_wrapped_full_line_is_no_break():
    assert not _hard_break(line("Do not spill fuel during refueling. ", False), NEXT)
    failure = line("Failure to do so may result in death", False, 11)
    assert not _hard_break(line("Observe the following precautions. ", False), failure)
