"""Page anchors stay outside blocks of content (docs/conventions.md, "Page anchors")."""

from kb import lint
from kb.anchors import hoist


def check(body, want):
    got = hoist(body)
    assert got == want
    assert hoist(got) == got  # idempotent: relink runs it on every topic


def test_anchor_between_numbered_steps_goes_before_the_list():
    check('Intro.\n\n1. Direct air\n<a id="page-345"></a>\n2. Open', 'Intro.\n\n<a id="page-345"></a>\n\n1. Direct air\n2. Open')


def test_anchor_inside_a_list_item_goes_before_the_list():
    check('1. Direct air\n2. <a id="page-345"></a>Open the vent', '<a id="page-345"></a>\n\n1. Direct air\n2. Open the vent')


def test_anchor_paragraph_between_items_closes_the_list_up():
    check('- a\n\n<a id="page-156"></a>\n\n- b', '<a id="page-156"></a>\n\n- a\n- b')


def test_word_hyphenated_across_the_page_turn_is_joined():
    check('The average his-<a id="page-130"></a> tory is divided.', '<a id="page-130"></a>\n\nThe average history is divided.')


def test_anchor_in_mid_sentence_goes_before_the_paragraph():
    check(
        "One.\n\n(When changing the setting <a id=\"page-137\"></a>continuously, release.)",
        "One.\n\n<a id=\"page-137\"></a>\n\n(When changing the setting continuously, release.)",
    )


def test_anchor_in_a_table_cell_goes_before_the_table():
    check(
        '<table>\n<tr><td>A</td></tr>\n<tr><td><a id="page-505"></a>Maximum</td></tr>\n</table>',
        '<a id="page-505"></a>\n\n<table>\n<tr><td>A</td></tr>\n<tr><td>Maximum</td></tr>\n</table>',
    )


def test_anchor_inside_a_box_goes_before_the_box():
    check(
        '> [!CAUTION]\n> **WARNING**\n>\n> - one\n>\n> <a id="page-60"></a>\n>\n> - two',
        '<a id="page-60"></a>\n\n> [!CAUTION]\n> **WARNING**\n>\n> - one\n>\n> - two',
    )


def test_anchors_between_blocks_stay_and_consecutive_ones_group():
    body = '<a id="page-30"></a>\n\n# Title\n\nPara.\n\n<a id="page-31"></a>\n\nNext.'
    check(body, body)
    check('Para.\n\n<a id="page-31"></a>\n\nA <a id="page-32"></a>B', 'Para.\n\n<a id="page-31"></a>\n<a id="page-32"></a>\n\nA B')


def test_lint_reports_an_anchor_inside_a_block():
    [(page, msg)] = lint.check('2. <a id="page-345"></a>Open the vent')
    assert page == 345 and msg.startswith("page anchor inside a block")
    assert lint.check('<a id="page-345"></a>\n\n2. Open') == []


def test_anchor_line_directly_above_the_next_step_goes_before_the_list():
    # p. 127: "1. …" / blank / anchor / "2. …" with no blank line between anchor and step
    check('1. Select.\n\n<a id="page-127"></a>\n2. Press.', '<a id="page-127"></a>\n\n1. Select.\n2. Press.')
