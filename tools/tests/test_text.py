from kb.text import join_lines, normalise, slugify, title_matches


def test_slugify_keeps_words_and_numbers():
    assert slugify("Airbag manual on-off system") == "airbag-manual-on-off-system"
    assert slugify("Gauges and meters (12.3-inch display)") == "gauges-and-meters-12-3-inch-display"
    assert slugify("Smart entry & start system") == "smart-entry-and-start-system"


def test_join_lines_undoes_word_breaks():
    assert join_lines(["To achieve a proper seating posi-", "tion, do not recline"]) == (
        "To achieve a proper seating position, do not recline"
    )


def test_join_lines_keeps_real_hyphens_before_capitals_and_digits():
    assert join_lines(["approved to UN-", "R129"]) == "approved to UN-R129"


def test_join_lines_joins_after_slash_without_space():
    assert join_lines(["SRS driver airbag/", "front passenger airbag"]) == (
        "SRS driver airbag/front passenger airbag"
    )


def test_normalise_maps_symbol_font_glyphs():
    assert normalise("(\uf0aeP.34)") == "(→P.34)"


def test_join_lines_word_broken_across_a_page_turn_keeps_the_anchor_before_the_word():
    assert join_lines(["(When changing the setting continu-", '<a id="page-137"></a> ously, release']) == (
        '(When changing the setting <a id="page-137"></a>continuously, release'
    )


def test_normalise_maps_symbol_font_math_glyphs():
    assert normalise("80.5 \uf0b4 88.3 mm") == "80.5 × 88.3 mm"
    assert normalise("1 \uf0be 6 mm") == "1 — 6 mm"
    assert normalise("\uf0b7 Similar") == "• Similar"


def test_title_matches_first_line_of_wrapped_title():
    assert title_matches("Seat belts", "Seat belts")
    assert title_matches("Airbag manual on-off", "Airbag manual on-off system")
    # p. 126: the title wraps inside a word
    assert title_matches("Energy monitor/con-", "Energy monitor/consumption screen")
    assert not title_matches("Energy mon", "Energy monitor/consumption screen")


def test_dingbat_bullets_stored_as_letters():
    from kb.text import normalise

    assert normalise("l", "ZapfDingbats") == "●"
    assert normalise("n", "ZapfDingbats") == "■"
    assert normalise("■", "ZapfDingbats") == "■"
    assert normalise("nl", "Arial") == "nl"
