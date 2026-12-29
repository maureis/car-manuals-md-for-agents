from kb.toc import parse_toc


def test_parts_sections_and_topics(manual):
    toc = parse_toc(manual, [2, 3, 4, 5])
    parts = toc["parts"]
    assert [p["num"] for p in parts] == list(range(1, 9))
    assert parts[1]["title"] == "Vehicle status information and indicators"
    assert parts[0]["slug"] == "1-for-safety-and-security"

    s11 = parts[0]["sections"][0]
    assert s11["slug"] == "1-1-for-safe-use"
    assert [(t["title"], t["page"]) for t in s11["topics"]] == [
        ("Before driving", 30),
        ("For safe driving", 31),
        ("Seat belts", 33),
        ("SRS airbags", 37),
        ("Exhaust gas precautions", 45),
    ]
    assert sum(len(s["topics"]) for p in parts for s in p["sections"]) == 116


def test_wrapped_titles_and_column_breaks(manual):
    toc = parse_toc(manual, [2, 3, 4, 5])
    s21 = toc["parts"][1]["sections"][0]
    assert s21["topics"][1]["title"] == "Gauges and meters (7-inch display)"
    s32 = toc["parts"][2]["sections"][1]
    assert s32["title"] == "Opening, closing and locking the doors"
    # 7-2 continues from page 4 into the left column of page 5
    s72 = toc["parts"][6]["sections"][1]
    assert s72["topics"][-1]["title"] == "If the vehicle becomes stuck"


def test_front_and_back_matter(manual):
    toc = parse_toc(manual, [2, 3, 4, 5])
    assert [t["page"] for t in toc["front"]] == [6, 9, 10, 11]
    assert [t["title"] for t in toc["back"]] == ["What to do if... (Troubleshooting)", "Alphabetical Index"]


def test_wrapped_topic_title_with_hyphenated_word_matches():
    import sys
    from pathlib import Path

    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from build import title_matches

    assert title_matches("Smart entry & start sys-", "Smart entry & start system")
    assert not title_matches("Smart entry & start sys", "Smart entry & start system")
    assert title_matches("Child restraint", "Child restraint systems")


def test_part_title_page_running_over_two_pages_is_left_out(manual):
    import sys
    from pathlib import Path

    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from build import is_contents_page, part_pages

    parts = [
        {"num": 1, "sections": [{"topics": [{"page": 30}]}]},
        {"num": 2, "sections": [{"topics": [{"page": 96}]}]},
        {"num": 3, "sections": [{"topics": [{"page": 132}]}]},
        {"num": 4, "sections": [{"topics": [{"page": 179}]}]},
    ]
    manual_json = {"parts": parts, "back": [], "page_count": 648}
    assert part_pages(manual_json, 1, manual) == (30, 94)
    assert part_pages(manual_json, 3, manual) == (132, 176)
    assert is_contents_page(manual, 177) and is_contents_page(manual, 178)
    assert not is_contents_page(manual, 176)
