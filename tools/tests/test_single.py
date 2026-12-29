"""The single-column reader (kb/single.py), pinned to pages of the Corolla multimedia manual."""

import pytest

from kb import single, toc

CACHE = {}


@pytest.fixture(scope="session")
def body(multimedia):
    def read(first, last):
        figure = lambda page, index: (f"p{page:03d}-{index}.webp", "x")
        return single.topic_body(multimedia, first, last, lambda p: f"t.md#page-{p}", figure, CACHE)[0]
    return read


def test_outline_gives_every_topic(multimedia):
    front, parts, back = (toc.parse_outline(multimedia)[k] for k in ("front", "parts", "back"))
    assert [t["page"] for t in front][-4:] == [6, 8, 9, 11] and len(parts) == 9 and [t["page"] for t in back] == [303]
    assert sum(len(s["topics"]) for p in parts for s in p["sections"]) == 127


def test_side_figure_stands_in_its_step(body):
    text = body(95, 95)
    assert '6. Set each item.\n\n   ![x](figures/p095-3.webp)\n\n   "Treble" : Adjusts the level of the treble.' in text
    assert "> [!NOTE]\n> **INFORMATION**\n>\n> Adjust the Treble" in text


def test_merged_cells_become_an_html_table(body):
    text = body(142, 143)
    assert '<td rowspan="2">This function may not be displayed' in text
    assert "| The phone was connected after Android Auto was stopped. |" in text


def test_boxed_sub_heading(body):
    assert "\n### Predictive Deceleration Support\n" in body(80, 84)


def test_symbols_drawn_as_vectors_stay_in_their_cells(body):
    text = body(9, 10)
    assert "| ![x](figures/p009-1.webp) | WARNING : Explains" in text
    assert "| ![x](figures/p009-6.webp) | Indicates the action" in text


def test_url_in_a_cell_is_joined_without_spaces(body):
    assert "https://www.toyota-europe.com/manual?parameter=om9aq49e.corolla.2610.hev.mm" in body(6, 7)


def test_footnote_stands_before_the_next_heading(body):
    text = body(241, 244)
    assert text.rindex("\\*1 : This function is not available") < text.index("## Editing templates")


def test_box_with_a_repeated_head_is_one_box(body):
    text = body(259, 264)
    assert "Strongly rubbing the camera lens may cause" in text
    assert ">   - Do not allow organic solvent" in text and "\n> - Do not expose the camera" in text


def test_vector_badge_is_a_figure(body):
    assert "certification information\n\n![x](figures/p272-1.webp)" in body(268, 276)


def test_alphabetical_index(multimedia):
    text = single.index_body(multimedia, 303, 306, lambda p: f"t.md#page-{p}")
    assert "- **Gracenote®** [184](t.md#page-184),[268](t.md#page-268)" in text
    assert "- **Displaying information for a point** [149](t.md#page-149)" in text
    assert "  - Outgoing or incoming call history [218](t.md#page-218)" in text


def test_space_before_punctuation_after_a_boxed_letter(multimedia):
    figure = lambda page, index: (None, "`B`") if page == 264 and index > 1 else (f"p{page}-{index}.webp", "x")
    text = single.topic_body(multimedia, 259, 264, lambda p: f"t.md#page-{p}", figure, {})[0]
    assert "at point `B`. However" in text
