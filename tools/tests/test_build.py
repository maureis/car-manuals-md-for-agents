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


def test_front_and_back_matter_pages(manual):
    data = json.loads(MANUAL.read_text())
    assert build.part_pages(data, "front", manual) == (6, 28)  # p. 29 is part 1's title page
    assert build.part_pages(data, "back", manual) == (532, 648)
    omitted = json.loads(MANUAL.read_text())
    omitted["back"][1]["omit"] = True  # an entry left out on purpose ends the back matter before it
    assert build.part_pages(omitted, "back", manual) == (532, 534)


def test_manual_order_runs_from_front_to_back_matter_without_omitted_entries():
    data = json.loads(MANUAL.read_text())
    order = build.topics_in_order(data)
    paths = [build.topic_path(*o) for o in order]
    assert paths[0] == "front-matter/for-your-information.md"
    assert paths[-1] == build.topic_path(*order[-1]) and paths[-1].startswith("back-matter/")
    data["back"][1]["omit"] = True  # entries marked "omit" leave the order
    assert "back-matter/alphabetical-index.md" not in [build.topic_path(*o) for o in build.topics_in_order(data)]
    first = paths.index("1-for-safety-and-security/1-1-for-safe-use/before-driving.md")
    assert build.nav(order, first)[0] == "[Pictorial index](../../front-matter/pictorial-index.md)"
    assert build.nav(order, len(order) - 1)[1] == "—"


def test_matter_breadcrumb_and_page_targets():
    data = json.loads(MANUAL.read_text())
    order = build.topics_in_order(data)
    head, _ = build.nav_blocks(order, 3, [11, 28], "pictorial-index")
    assert head.startswith("📚 [Index](../INDEX.md) › Front matter · pages 11–28")
    links = build.page_links(data)
    assert links[11][0] == "front-matter/pictorial-index.md"
    assert links[533][0] == "back-matter/what-to-do-if-troubleshooting.md"
    assert links[535][0] == "back-matter/alphabetical-index.md"
    data["back"][1]["omit"] = True
    assert 535 not in build.page_links(data)  # an omitted entry's pages get no target
