"""Which topic a page link means on a page shared by topics (cases from the Corolla manual)."""

from kb.linktarget import choose, context, labels_on_page

GAUGES = ("gauges.md", ["Adjusting the clock"], False)  # ends on p. 109
MID7 = ("mid7.md", ["Multi-information display (7-inch display)", "Display", "Menu icons"], True)


def pick(line, candidates, previous="", default=None):
    pos = line.index("[P.")
    return choose(context(line, pos, previous), candidates, default or candidates[0][0])


def test_reference_means_the_topic_starting_on_the_page():
    assert pick("Presents the driver with a variety of vehicle data (→[P.109](x.md#page-109))", [GAUGES, MID7]) == "mid7.md"


def test_words_naming_a_heading_of_the_ending_topic_keep_it():
    assert pick("`D` Clock (→[P.109](x.md#page-109))", [GAUGES, MID7]) == "gauges.md"


def test_two_topics_starting_on_one_page():
    lost = ("lost.md", ["If you lose your keys", "When an electronic key is lost"], True)
    key = ("key.md", ["If the electronic key does not operate properly", "When the electronic key does not work properly"], True)
    # each link goes to the topic whose heading its words name
    assert pick("- The electronic key may not be functioning properly. (→[P.488](x.md#page-488))", [lost, key]) == "key.md"
    assert pick("### If you lose your mechanical keys →[P.488](x.md#page-488)", [lost, key]) == "lost.md"
    # a link alone on its line reads the line before it
    assert pick("> →[P.488](x.md#page-488)", [lost, key], previous="> #### When an electronic key is lost") == "lost.md"


def test_a_reference_closing_an_item_reads_the_whole_item():
    # p. 532: the sentence before the link names no heading; the item's first sentence does,
    # and "lose … keys" covers all of "If you lose your keys"
    lost = ("lost.md", ["If you lose your keys", "When an electronic key is lost", "If you lose your keys"], True)
    key = ("key.md", ["If the electronic key does not operate properly", "When the electronic key does not work properly"], True)
    line = ("- If you lose your electronic keys, the risk of vehicle theft increases significantly. Contact any "
            "authorized Toyota retailer or Toyota authorized repairer, or any reliable repairer immediately. "
            "(→[P.488](x.md#page-488))")
    previous = "- If you lose your mechanical keys, new genuine mechanical keys can be made. (→[P.488](x.md#page-488))"
    assert pick(line, [lost, key], previous=previous) == "lost.md"


def test_a_line_after_a_hard_break_continues_the_paragraph():
    # p. 12: "(Replacing method: P.429 …)" under the bold line "Light bulbs …\"
    bulbs = ("bulbs.md", ["Light bulbs"], True)
    fuses = ("fuses.md", ["Checking and replacing fuses"], False)
    line = "(Replacing method: [P.429](x.md#page-429), Watts: [P.513](y.md#page-513))"
    previous = "**Light bulbs of the exterior lights for driving**\\"
    assert pick(line, [fuses, bulbs], previous=previous) == "bulbs.md"
    assert pick(line, [fuses, bulbs]) == "fuses.md"  # without the line before, "replacing" names the fuses


def test_only_the_sentence_holding_the_link_counts():
    battery = ("battery.md", ["If the 12-volt battery is discharged"], True)
    key = ("key.md", ["Stopping the hybrid system", "Changing power switch modes"], False)
    line = ("The hybrid system cannot be started using the smart entry & start system. "
            "Refer to [P.490](x.md#page-490) to restart the hybrid system.")
    assert pick(line, [key, battery]) == "battery.md"


def test_children_matches_child_and_a_tie_goes_to_the_starter():
    riding = ("riding.md", ["When children are in the vehicle"], False)
    restraint = ("restraint.md", ["Child restraint systems", "Table of contents"], True)
    line = "> The rear seats are safer for infants and children than the front passenger seat. (→[P.48](x.md#page-48))"
    assert pick(line, [riding, restraint]) == "restraint.md"


def test_link_text_and_urls_are_not_context():
    # the address of an earlier link on the line must not bring in its topic's name
    line = "### Overview (→[P.104](../clock-adjusting.md#page-104), [109](x.md#page-109))"
    assert choose(context(line, line.index("[109]")), [GAUGES, MID7], "gauges.md") == "mid7.md"


def test_labels_are_the_headings_on_that_page():
    text = '<a id="page-1"></a>\n\n# T\n\n## A\n\n<a id="page-2"></a>\n\n## B\n\n> #### C\n\n<a id="page-3"></a>\n\n## D\n'
    assert labels_on_page(text, 2, False, "T") == ["B", "C"]
    assert labels_on_page(text, 1, True, "T") == ["T", "A", "T"]
    assert labels_on_page(text, 9, False, "T") is None


def test_an_icon_in_front_of_a_heading_is_not_a_label_word():
    text = '<a id="page-532"></a>\n\n### ![Figure, page 532](figures/p532-1.webp) You lose your keys\n'
    assert labels_on_page(text, 532, False, "T") == ["You lose your keys"]


def test_an_indented_index_entry_reads_its_parent_entry():
    # alphabetical index, p. 540: "Light bulbs" › "Replacing 429"
    bulbs = ("bulbs.md", ["Light bulbs"], True)
    fuses = ("fuses.md", ["Checking and replacing fuses"], False)
    line = "  - Replacing [429](x.md#page-429)"
    pos = line.index("[429]")
    assert choose(context(line, pos), [fuses, bulbs], "fuses.md", parent="- **Light bulbs**") == "bulbs.md"
    assert choose(context(line, pos), [fuses, bulbs], "fuses.md") == "fuses.md"


def test_a_group_entry_does_not_outvote_the_sub_entry():
    # p. 537 "Emergency, in case of" › "If you lose your keys 488"; p. 539 "Multi-information
    # display" › "Clock 103, 109": the parent names no whole title, the sub-entry decides
    lost = ("lost.md", ["If you lose your keys", "When an electronic key is lost", "If you lose your keys"], True)
    key = ("key.md", ["If the electronic key does not operate properly",
                      "In case of a smart entry & start system malfunction or other key-related problems",
                      "If the electronic key does not operate properly"], True)
    line = "  - If you lose your keys [488](x.md#page-488)"
    assert choose(context(line, line.index("[488]")), [lost, key], "lost.md", parent="- **Emergency, in case of**") == "lost.md"
    gauges = ("gauges.md", ["Adjusting the clock"], False)
    mid7 = ("mid7.md", ["Multi-information display (7-inch display)", "Display", "Multi-information display (7-inch display)"], True)
    line = "  - Clock [103](g.md#page-103), [109](x.md#page-109)"
    assert choose(context(line, line.index("[109]")), [gauges, mid7], "gauges.md", parent="- **Multi-information display**") == "gauges.md"


def test_a_generic_sub_entry_goes_to_the_topic_starting_there():
    # alphabetical index, p. 535: "Electronic roof sunshade" › "Operation 171". "Operation" is
    # no heading word, so "Preventing accidental operation (window lock switch)" at the end of
    # "Power windows" does not win over "Panoramic moon roof", which starts on p. 171
    windows = ("windows.md", ["Preventing accidental operation (window lock switch)"], False)
    roof = ("roof.md", ["Opening and closing the electronic sunshade", "Panoramic moon roof"], True)
    line = "  - Operation [171](x.md#page-171)"
    assert choose(context(line, line.index("[171]")), [windows, roof], "windows.md",
                  parent="- **Electronic roof sunshade**") == "roof.md"


def test_a_tie_on_a_shared_page_goes_to_the_topic_starting_there():
    # alphabetical index, p. 537: "Electronic key 132, 134". On p. 134 "Keys" has only
    # mechanical-key headings and "Digital Key" starts there: "key" ties, the starter wins
    keys = ("keys.md", ["Using the mechanical key", "If you lose your mechanical keys", "If a wrong key is used"], False)
    digital = ("digital.md", ["Digital Key", "Free/open source software information", "Digital key usage conditions"], True)
    line = "- **Electronic key** [132](keys.md#page-132), [134](digital.md#page-134)"
    assert choose(context(line, line.index("[134]")), [keys, digital], "keys.md") == "digital.md"


def test_one_general_word_does_not_name_a_topic_that_only_ends_on_the_page():
    # PZ49X-9AQ47-EN, p. 511: "engine" also stands in a heading of the topic ending there
    battery = ("battery.md", ["To prevent damaging the vehicle (M20A-FXS engine)"], False)
    overheats = ("overheats.md", ["If your vehicle overheats", "Correction procedures"], True)
    line = "- Red zone: the engine may be overheating. Stop the vehicle immediately and check the engine coolant. (→[P.511](x.md#page-511))"
    assert pick(line, [battery, overheats]) == "overheats.md"
