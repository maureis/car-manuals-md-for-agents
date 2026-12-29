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
