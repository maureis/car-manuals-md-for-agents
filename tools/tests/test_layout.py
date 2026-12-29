"""Regression tests for page reading and rendering, pinned to pages of the manual checked by eye."""

from kb.layout import Box, Table, read_page
from kb.render import Renderer, group_lines


class Names(dict):
    """figure_name stand-in: every figure gets its bare published name."""

    def __missing__(self, key):
        return (f"p{key[0]:03d}-{key[1]}.webp", f"Figure, page {key[0]}")


def render(info, links=None):
    r = Renderer(links or {}, Names(), "1-x/1-1-x/topic.md")
    return r.blocks(group_lines([it for it in info.items if not isinstance(it, Box)]))  # boxes render in build


def test_framed_figures_on_airbag_switch_page(manual):
    info = read_page(manual, 46)
    assert [f.framed for f in info.figures] == [True, True]


def test_inline_triangle_icon_joins_its_sentence(manual):
    md = render(read_page(manual, 30))
    assert "Always align the ![" in md and "marks `A`." in md


def test_boxed_letter_line_merges_with_its_full_stop(manual):
    md = render(read_page(manual, 35))
    assert "1. Push the seat belt shoulder anchor down while pressing the release button `A`." in md


def test_hard_line_break_inside_warning_bullet(manual):
    info = read_page(manual, 32)
    box = next(it for it in info.items if isinstance(it, Box))
    r = Renderer({}, Names(), "1-x/1-1-x/topic.md")
    md = r.blocks(group_lines(box.items, in_box=True), in_box=True)
    assert "driver’s seat while driving.\\\n  Doing so could cause" in md


def test_circled_numbers_are_text_in_table_header(manual):
    info = read_page(manual, 57)
    table = next(it for it in info.items if isinstance(it, Table))
    cells = {"".join(ln.text for ln in lines) for _, _, _, _, lines in table.cells}
    assert {"①", "②", "③", "④"} <= cells


def test_rule_drawn_table_holds_its_illustrations(manual):
    info = read_page(manual, 65)
    table = next(it for it in info.items if isinstance(it, Table))
    assert (table.rows, table.cols) == (4, 3)
    figs = [s.text for _, _, _, _, lines in table.cells for ln in lines for s in ln.spans if s.text.startswith("{{fig:")]
    assert len(figs) == 3


def test_icon_legend_entries_stay_separate(manual):
    md = render(read_page(manual, 55))
    entries = [p for p in md.split("\n\n") if p.startswith("![") and "Suitable for" in p]
    assert len(entries) == 3


def test_bare_page_reference_is_linked(manual):
    links = {50: ("1-for-safety-and-security/1-2-child-safety/child-restraint-systems.md", "Child restraint systems")}
    r = Renderer(links, Names(), "1-for-safety-and-security/1-2-child-safety/child-restraint-systems.md")
    assert r.inline("refer to P.50 for") == "refer to [P.50](child-restraint-systems.md#page-50) for"


def test_lint_catches_a_heading_cut_in_two():
    from kb.lint import check

    found = check('<a id="page-82"></a>\n\n### When braking (regenerative\n\n**braking)**\n')
    assert [p for p, _ in found] == [82, 82]


def test_lint_accepts_a_paragraph_opened_by_a_lower_case_brand_name():
    from kb.lint import check

    # p. 370: "iPhone is a trademark of Apple Inc. ..." is printed so
    assert check('<a id="page-370"></a>\n\nText.\n\niPhone is a trademark of Apple Inc.\n') == []
    assert check("Text.\n\nthe rest\n") != []


def test_two_line_heading_stays_one_heading(manual):
    md = render(read_page(manual, 82))
    assert "### When braking (regenerative braking)" in md


def test_icon_opening_a_line_mid_sentence_runs_on(manual):
    md = render(read_page(manual, 152))
    assert "last position set using the ![Figure, page 152](figures/p152-3.webp) switch on the back door or on the multi-information display." in md


def test_sub_bullets_nest_under_a_numbered_step(manual):
    items = [it for p in (145, 146) for it in read_page(manual, p).items if not isinstance(it, Box)]
    md = Renderer({}, Names(), "1-x/1-1-x/topic.md").blocks(group_lines(items))
    assert "\n   - Perform the entire kick operation within 1 second." in md


def test_page_anchor_between_list_items_keeps_the_list_whole():
    from kb.render import Block, _join_blocks

    blocks = [Block("bullet"), Block("anchor"), Block("bullet")]
    out = _join_blocks(["- a", '<a id="page-156"></a>', "- b"], blocks)
    assert out == '- a\n- <a id="page-156"></a>b'


def test_boxed_letter_opening_a_line_mid_sentence_runs_on(manual):
    md = render(read_page(manual, 163))
    assert "Press and hold the lock release button `A` when lowering the head restraint." in md


def test_icon_left_of_a_hanging_legend_entry_is_not_joined_mid_sentence(manual):
    md = render(read_page(manual, 61))
    assert "rear-facing child ![" not in md


def test_paragraphs_inside_a_table_cell_stay_apart(manual):
    info = read_page(manual, 368)
    table = next(it for it in info.items if isinstance(it, Table))
    md = Renderer({}, Names(), "1-x/1-1-x/topic.md").table(table)
    assert "Foreign matter detected<br>If a metallic foreign object" in md
    assert "of the charging tray.<br>Also, if a case or cover" in md


def test_page_anchor_between_list_items_goes_into_the_next_item(manual):
    items = read_page(manual, 344).items + ['<a id="page-345"></a>'] + read_page(manual, 345).items
    r = Renderer({}, Names(), "1-x/1-1-x/topic.md")
    md = r.blocks(group_lines([it for it in items if not isinstance(it, Box)]))
    assert '1. Direct air flow to the left or right, up or down\n2. <a id="page-345"></a>Open the vent' in md


# ---------------------------------------------------------------- part 8 (pp. 504-530)


def table_md(info, n=0):
    r = Renderer({}, Names(), "8-x/8-1-x/topic.md")
    return r.table([it for it in info.items if isinstance(it, Table)][n])


def test_full_width_heading_bar_cuts_the_page(manual):
    # "Engine" sits on a bar across both columns, below the two engine figures (p. 506)
    md = render(read_page(manual, 506))
    assert md.index("figures/p506-2.webp") < md.index("## Engine")


def test_printed_line_breaks_inside_table_cells(manual):
    md = table_md(read_page(manual, 508))
    assert "▶ 2ZR-FXE engine<br>4.2 L (4.4 qt., 3.7 Imp. qt.)<br>▶ M20A-FXS engine<br>4.6 L" in md
    # a wrapped label keeps running on: "Without fil-" + "ter"
    assert "<td>Without filter</td>" in md  # a table without a header row is HTML


def test_cell_bullets_start_new_lines(manual):
    md = table_md(read_page(manual, 509))
    assert "Use either of the following:<br>• “Toyota Super Long Life Coolant”<br>• Similar" in md


def test_unit_exponent_and_multiplication_sign(manual):
    md = table_md(read_page(manual, 506))
    assert "80.5 × 88.3 mm (3.17 × 3.48 in.)" in md and "1798 cm³ (109.7 cu. in.)" in md


def test_table_grid_follows_drawn_rules(manual):
    # find_tables puts a column edge off the rules here; the rule-drawn grid is used instead
    md = table_md(read_page(manual, 509))
    assert "<td>Gasoline engine</td>" in md and "<td>Power control unit</td>" in md


def test_bold_lead_line_with_symbol_arrow_stays_bold(manual):
    md = render(read_page(manual, 515))
    assert "settings of My Settings. (→P.176)**" in md


def test_switch_icons_on_key_caps_are_figures(manual):
    info = read_page(manual, 515)
    assert len(info.figures) == 10  # gear x2, on/off toggles, < > ^ v, OK x2
    md = render(info)
    assert "2. 7-inch display meter: Press ![Figure, page 515](figures/p515-5.webp) or ![Figure, page 515](figures/p515-6.webp) to select" in md


def test_chart_grid_inside_figure_frame_takes_the_frame(manual):
    # the viscosity chart's axis labels and callout B sit between its grid and the frame (p. 508)
    fig = read_page(manual, 508).figures[0]
    assert fig.framed and fig.rect.y1 > 233


def test_page_anchor_after_word_hyphenated_across_pages(manual):
    flow = [it for it in read_page(manual, 508).items if not isinstance(it, Box)]
    flow += ['<a id="page-509"></a>'] + [it for it in read_page(manual, 509).items if not isinstance(it, Box)]
    md = render_flow(flow)
    assert 'higher viscosity <a id="page-509"></a> (one with' in md


def render_flow(items):
    r = Renderer({}, Names(), "8-x/8-1-x/topic.md")
    return r.blocks(group_lines(items))


# ---------------------------------------------------------------- part 2 (pp. 96-130)


def test_round_warning_light_icons_stay_figures(manual):
    # ringed icons (power steering, tire pressure) are pictures, not unreadable circled numbers
    info = read_page(manual, 97)
    assert len(info.figures) == 28
    assert "◯" not in render(info)


def test_icon_on_small_white_ground_is_one_figure(manual):
    # "<", ">" and "OK" switch key caps: tiny art on a white ground (p. 103)
    md = render(read_page(manual, 103))
    assert "Press the ![Figure, page 103](figures/p103-2.webp) or ![Figure, page 103](figures/p103-3.webp) meter control switch" in md
    assert "Press and hold the ![Figure, page 103](figures/p103-4.webp) meter control switch." in md


def test_picture_of_small_pieces_inside_frame(manual):
    # rows of bar segments, each thinner than MIN_DIM, inside one frame (p. 112)
    info = read_page(manual, 112)
    assert [f.framed for f in info.figures] == [True, True, True]


def test_tinted_box_with_callout_letters_is_a_figure(manual):
    # a screen drawn only with rectangles, its callout letters beside it (p. 120)
    info = read_page(manual, 120)
    assert any(f.rect.y0 < 120 and f.rect.x0 < 60 for f in info.figures)
    assert "`A`\n\n`B`\n\n`C`" not in render(info)


def test_circled_number_on_white_ground_is_text(manual):
    md = render(read_page(manual, 61))
    assert "<td>④ *3</td>" in md  # a table without a header row is HTML


def test_lettered_entry_with_icons_and_second_icon_line(manual):
    md = render(read_page(manual, 110))
    assert (
        "`A` ![Figure, page 110](figures/p110-8.webp) / ![Figure, page 110](figures/p110-9.webp): Select menu icons, "
        "scroll the screen and move the cursor\\\n![Figure, page 110](figures/p110-10.webp)"
    ) in md


def test_bullet_with_only_an_icon_keeps_its_description_apart(manual):
    md = render(read_page(manual, 114))
    assert "- ![Figure, page 114](figures/p114-4.webp)\n\nSelect to display/not display the audio" in md


def test_icons_attached_to_pieces_of_one_line_keep_their_order(manual):
    md = render(read_page(manual, 115))
    assert "![Figure, page 115](figures/p115-2.webp) / ![Figure, page 115](figures/p115-6.webp) / ![Figure, page 115](figures/p115-1.webp)" in md


def test_step_lines_with_icons_stay_in_the_step(manual):
    md = render(read_page(manual, 118))
    assert "meter control switch for the side that ![Figure, page 118](figures/p118-8.webp) is displayed" in md
    assert "select ![Figure, page 118](figures/p118-11.webp) to set for display/not display the item." in md


def test_icon_legend_with_captions(manual):
    md = render(read_page(manual, 97))
    assert "![Figure, page 97](figures/p097-3.webp) High coolant temperature warning light\\*2 (→P.444)" in md
    assert "![Figure, page 97](figures/p097-18.webp) (Flashes or illuminates) PCS warning light\\*1 (→P.449)" in md
    md = render(read_page(manual, 98))
    assert "![Figure, page 98](figures/p098-8.webp) (Green/White/Yellow [Flashes]) LTA indicator (→P.254)" in md
    md = render(read_page(manual, 99))
    assert "![Figure, page 99](figures/p099-14.webp) “PASSENGER AIR BAG” indicator\\*1, 6 (→P.46)" in md


def test_label_value_table_has_no_header_row_and_renders_as_html(manual):
    info = read_page(manual, 510)
    tables = [it for it in info.items if isinstance(it, Table)]
    assert tables and not any(t.header for t in tables)
    md = Renderer({}, Names(), "1-x/1-1-x/topic.md").table(tables[0])
    assert md.startswith("<table>") and "|---" not in md


def test_shaded_first_row_is_a_header_row(manual):
    for pno in (516, 62, 507):  # column headers; p. 507 has an empty corner cell
        tables = [it for it in read_page(manual, pno).items if isinstance(it, Table)]
        assert any(t.header for t in tables), pno


def test_stacked_icons_before_a_full_stop_are_not_an_icon_legend(manual):
    # p. 414: three "OK" icons, each opening the last line of a step ("... and then press" /
    # "[OK]."), stand in one column; only a full stop beside them, so no legend: the steps run on
    md = render(read_page(manual, 414))
    assert "to select “TPWS setting” and then press ![Figure, page 414](figures/p414-8.webp)." in md
    assert "\n\n![" not in md.split("Install the desired wheel set.")[1].split("8. Select")[0]


def test_boxed_letter_in_brackets_has_no_inner_space(manual):
    md = render(read_page(manual, 419))
    assert "Unlock the filter cover (`A`), pull" in md


# ---- chapter 7

def _tables(manual, pno):
    return [it for it in read_page(manual, pno).items if isinstance(it, Table)]


def _cell_texts(table):
    return [" ".join(ln.text for ln in lines) for _, _, _, _, lines in table.cells]


def test_icon_cell_caption_stays_text(manual):
    # the icon column of a "Warning light | Details/Actions" table is not taken as the icon's frame
    tables = _tables(manual, 444)
    assert len(tables) == 3 and all((t.rows, t.cols, t.header) == (2, 2, True) for t in tables)
    assert any("(Red)" in c for c in _cell_texts(tables[0]))
    info = read_page(manual, 444)
    assert all(f.rect.width < 40 for f in info.figures)  # the icon's own ground, not the whole cell


def test_icon_outline_is_not_a_column_rule(manual):
    tables = _tables(manual, 449)
    assert [(t.rows, t.cols) for t in tables] == [(2, 2)] * 5


def test_table_does_not_run_into_the_text_below_its_rules(manual):
    tables = _tables(manual, 451)
    assert [(t.rows, t.cols) for t in tables] == [(2, 2), (2, 2)]
    md = render(read_page(manual, 451))
    assert "### Warning buzzer" in md


def test_two_framed_photos_joined_by_a_callout_line_are_not_a_table(manual):
    assert _tables(manual, 491) == []


def test_full_width_line_split_by_boxed_letters(manual):
    md = render(read_page(manual, 491))
    assert "clamp to `A` on your vehicle and connect the clamp" in md
    assert "at the other end of the negative cable to `D`." in md


def test_pdf_line_joining_two_cells_is_split(manual):
    table = _tables(manual, 478)[0]
    assert "Rear left-hand side" in _cell_texts(table)


def test_bullet_wraps_under_its_leading_icon(manual):
    md = render(read_page(manual, 455))
    assert "BSM (Blind Spot Monitor) (if equipped)" in md


def test_rectangle_icon_on_a_key_cap_is_a_figure(manual):
    md = render(read_page(manual, 466))
    assert "turn the compressor switch to ![Figure, page 466]" in md


# ---------------------------------------------------------------- part 4 (pp. 179-336)


def box_md(info, n=0):
    box = [it for it in info.items if isinstance(it, Box)][n]
    r = Renderer({}, Names(), "4-x/4-1-x/topic.md")
    return r.blocks(group_lines(box.items, in_box=True), in_box=True)


def test_side_by_side_boxes_stay_two_boxes(manual):
    # two WARNING boxes side by side: a bar of the other box lies between a box's own bars (p. 181)
    info = read_page(manual, 181)
    assert len([it for it in info.items if isinstance(it, Box)]) == 2
    assert box_md(info, 1).startswith("- Do not adjust the positions of the steering wheel")


def test_failure_to_do_so_starts_a_new_line(manual):
    assert "Observe the following precautions.\\\nFailure to do so may result in death" in box_md(read_page(manual, 180))


def test_step_opened_by_an_icon_wraps_under_the_icon(manual):
    md = render(read_page(manual, 213))
    assert "1. ![Figure, page 213](figures/p213-3.webp) The headlights, daytime running lights (→P.213) and all the lights listed below turn on and off automatically." in md
    assert "back to ![Figure, page 213](figures/p213-11.webp) or ![Figure, page 213](figures/p213-12.webp)." in md
    assert "4. ![Figure, page 225](figures/p225-6.webp) Temporary operation" in render(read_page(manual, 225))


def test_icon_legend_entry_wraps_under_its_icon(manual):
    for page in (201, 204):
        md = render(read_page(manual, page))
        assert f"![Figure, page {page}](figures/p{page}-2.webp): While the power switch is in ON and the brake pedal depressed\\*, shift the shift lever" in md


def test_icon_entry_and_next_paragraph_stay_apart(manual):
    md = render(read_page(manual, 224))
    assert "Turns the rear fog light on\n\nReleasing the switch ring" in md


def test_flat_bar_icons_on_a_text_line_are_figures(manual):
    # the rear wiper icons are drawn only with flat dark bars (p. 228)
    md = render(read_page(manual, 228))
    assert "1. ![Figure, page 228](figures/p228-3.webp) Intermittent window wiper operation" in md
    assert "2. ![Figure, page 228](figures/p228-4.webp) Normal window wiper operation" in md


def test_icon_table_cells_are_not_figure_frames(manual):
    # cells of an icon table are a row of boxes: the icon is the figure, its caption stays text (p. 254)
    md = render(read_page(manual, 254))
    assert "| Indicator | Lane display | Steering icon | Situation |" in md
    assert "<br>Grey/White |" in md


def test_icons_inside_a_table_are_not_legend_icons(manual):
    md = render(read_page(manual, 265))
    assert md.count("![Figure, page 265]") == 9
    assert "| ![Figure, page 265](figures/p265-7.webp) | Preceding vehicle deceleration assistance is being performed |" in md
