"""build.py check on a tiny made-up manual: it passes clean, and each kind of fault is found."""

from pathlib import Path

from kb import check

PAGES = {
    10: "Part 1 Controls",
    11: "Lights The light switch turns the headlights on. See page 12.",
    12: "Low beams Turn the switch. Wipers The wiper lever has three positions.",
    13: "Washer fluid Pull the lever. 13",
}
MANUAL = {
    "xref": r"page (\d{1,4})((?:\s*,\s*\d{1,4})*)",  # BMW-style "See page 12."
    "parts": [{"slug": "1-controls", "sections": [{"slug": "1-1-controls", "topics": [
        {"slug": "lights", "page": 11}, {"slug": "wipers", "page": 12}]}]}],
}


class Page:
    def __init__(self, text):
        self.text = text

    def get_text(self):
        return self.text


class Doc(list):
    pass


DOC = Doc(Page(PAGES.get(p, "")) for p in range(1, 20))

LIGHTS = """---
title: "Lights"
pages: [11, 12]
---

<a id="page-11"></a>

# Lights

The light switch turns the headlights on. See [page 12](wipers.md#page-12).

![Light switch](figures/p011-1.webp)

<a id="page-12"></a>

## Low beams

Turn the switch.

---

end
"""
WIPERS = """---
title: "Wipers"
pages: [12, 13]
---

<a id="page-12"></a>

# Wipers

The wiper lever has three positions.

<a id="page-13"></a>

## Washer fluid

Pull the lever.

---

end
"""
INDEX = """# Index

- [Lights](1-controls/1-1-controls/lights.md), pp. 11–12
- [Wipers](1-controls/1-1-controls/wipers.md), pp. 12–13
"""


def build(tmp_path, lights=LIGHTS, wipers=WIPERS, index=INDEX, figure=True):
    topic_dir = tmp_path / "1-controls" / "1-1-controls"
    (topic_dir / "figures").mkdir(parents=True)
    (topic_dir / "lights.md").write_text(lights)
    (topic_dir / "wipers.md").write_text(wipers)
    (tmp_path / "INDEX.md").write_text(index)
    if figure:
        (topic_dir / "figures" / "p011-1.webp").write_bytes(b"")
    return check.run(MANUAL, DOC, tmp_path)


def test_clean_manual_has_no_findings(tmp_path):
    stats, issues = build(tmp_path)
    assert dict(issues) == {}
    assert stats["printed cross-references"] == 1 and stats["page links"] == 1


def test_broken_link_and_wrong_label(tmp_path):
    lights = LIGHTS.replace("[page 12](wipers.md#page-12)", "[page 13](wiper.md#page-12)")
    _, issues = build(tmp_path, lights=lights)
    assert "link target missing" in issues
    lights = LIGHTS.replace("[page 12](wipers.md#page-12)", "[page 13](wipers.md#page-12)")
    _, issues = build(tmp_path / "b", lights=lights)
    assert "page link label differs from its anchor" in issues


def test_printed_reference_without_a_link(tmp_path):
    lights = LIGHTS.replace("[page 12](wipers.md#page-12)", "page 12")
    _, issues = build(tmp_path, lights=lights)
    assert "printed cross-reference without a link" in issues


def test_missing_page_anchor_and_text_on_the_wrong_page(tmp_path):
    _, issues = build(tmp_path, wipers=WIPERS.replace('<a id="page-13"></a>', ""))
    assert "page anchors not one per page in order" in issues
    _, issues = build(tmp_path / "b", wipers=WIPERS.replace("## Washer fluid", "## Brake fluid"))
    assert "text after a page anchor not on that page" in issues


def test_figure_file_missing_or_unused(tmp_path):
    _, issues = build(tmp_path, figure=False)
    assert "figure file missing" in issues
    _, issues = build(tmp_path / "b", lights=LIGHTS.replace("![Light switch](figures/p011-1.webp)\n", ""))
    assert "figure file not used" in issues


def test_index_range(tmp_path):
    _, issues = build(tmp_path, index=INDEX.replace("pp. 12–13", "pp. 12–14"))
    assert "INDEX page range" in issues


def test_page_inside_a_part_without_a_topic(tmp_path):
    # the lights topic stops at p. 11, so p. 12 belongs to no topic though the part goes on
    lights = LIGHTS.replace("pages: [11, 12]", "pages: [11, 11]").replace(
        '<a id="page-12"></a>\n\n## Low beams\n\nTurn the switch.\n\n', "")
    wipers = WIPERS.replace("pages: [12, 13]", "pages: [13, 13]").replace('<a id="page-12"></a>\n\n', "")
    wipers = wipers.replace("# Wipers\n\nThe wiper lever has three positions.\n\n<a id=\"page-13\"></a>",
                            '<a id="page-13"></a>\n\n# Wipers')
    MANUAL["parts"][0]["sections"][0]["topics"][1]["page"] = 13
    try:
        _, issues = build(tmp_path, lights=lights, wipers=wipers,
                          index=INDEX.replace("pp. 11–12", "p. 11").replace("pp. 12–13", "p. 13"))
    finally:
        MANUAL["parts"][0]["sections"][0]["topics"][1]["page"] = 12
    assert issues["page inside a part without a topic"] == [12]


def test_heading_id_ignores_a_leading_icon():
    assert check._heading_id("![Figure, page 532](figures/p532-1.webp) You lose your keys") == "you-lose-your-keys"


def test_references_to_pages_without_a_file_need_no_link(tmp_path):
    # "page 3" is the table of contents (before the first entry), "page 18" an omitted index
    manual = dict(MANUAL, page_count=19, back=[{"slug": "index", "page": 18, "omit": True}])
    lights = LIGHTS.replace("The light switch", "Contents: page 3. Index: page 18. The light switch")
    doc = Doc(Page(PAGES.get(p, "")) for p in range(1, 20))
    doc[10] = Page("Lights Contents: page 3. Index: page 18. " + PAGES[11][7:])
    topic_dir = tmp_path / "1-controls" / "1-1-controls"
    (topic_dir / "figures").mkdir(parents=True)
    (topic_dir / "lights.md").write_text(lights)
    (topic_dir / "wipers.md").write_text(WIPERS)
    (topic_dir / "figures" / "p011-1.webp").write_bytes(b"")
    (tmp_path / "INDEX.md").write_text(INDEX)
    _, issues = check.run(manual, doc, tmp_path)
    assert dict(issues) == {}
    (tmp_path / "back-matter").mkdir()
    (tmp_path / "back-matter" / "index.md").write_text('---\ntitle: "Index"\npages: [18, 18]\n---\n\n<a id="page-18"></a>\n\n# Index\n\n---\n\nend\n')
    _, issues = check.run(manual, doc, tmp_path)
    assert "omitted entry has a file" in issues


def test_page_without_a_text_layer_is_not_compared(tmp_path):
    # p. 13 holds only its page number (an image page): the text after its anchor cannot be checked
    old = DOC[12]
    DOC[12] = Page("13")
    try:
        _, issues = build(tmp_path, wipers=WIPERS.replace("## Washer fluid", "## Brake fluid"))
    finally:
        DOC[12] = old
    assert "text after a page anchor not on that page" not in issues


def test_omitted_pages_and_bare_page_number_links():
    assert check.omitted_pages('---\npages: [547, 647]\nomitted_pages: "551–553, 614"\n---') == {551, 552, 553, 614}
    assert check.omitted_pages("---\npages: [1, 2]\n---") == set()
    # "P.53" and the page after it count as printed references; an index's bare "132" does not
    assert check._counted_links("seat: [P.53](a.md#page-53), [59](a.md#page-59)") == 2
    assert check._counted_links("- **Electronic key** [132](k.md#page-132), [134](d.md#page-134)") == 0


def test_a_page_left_out_needs_no_anchor(tmp_path):
    wipers = WIPERS.replace('pages: [12, 13]', 'pages: [12, 13]\nomitted_pages: "13"').replace(
        '<a id="page-13"></a>\n\n## Washer fluid\n\nPull the lever.\n\n', "")
    _, issues = build(tmp_path, wipers=wipers)
    assert "page anchors not one per page in order" not in issues
    assert "page inside a part without a topic" not in issues
