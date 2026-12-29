"""Tests of build.py helpers, pinned to the PZ49X-12T06-EN manual."""

import json
from pathlib import Path

import build

MANUAL = Path(__file__).resolve().parents[2] / "manuals" / "toyota-corolla-hev-hb-ts-pz49x-12t06-en" / "manual.json"


def test_last_part_stops_before_back_matter_title_page(manual):
    data = json.loads(MANUAL.read_text())
    assert build.part_pages(data, 8) == (504, 531)  # without the document: page before the back matter
    assert build.part_pages(data, 8, manual) == (504, 530)  # p. 531 is the "Index" title page
    assert build.part_pages(data, 1, manual) == (30, 94)
