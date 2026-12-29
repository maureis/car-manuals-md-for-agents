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
