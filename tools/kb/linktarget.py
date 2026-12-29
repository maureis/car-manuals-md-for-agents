"""Which topic a page link means when several topics share the target page.

A cross-reference "→P.126" names a page, and a page can hold the end of one topic and the start
of another (or two starts). The reference nearly always means the topic that starts on that
page: references point at where a subject begins. It means another topic on the page when the
words before the link name one of that topic's headings on the page ("Clock (→P.109)" →
"Adjusting the clock" at the end of the gauges topic).
"""

import re

STOP = set(
    "the and for with when from that this into are can will may not use using used refer details "
    "about vehicle vehicles system systems equipped display page see its your you "
    "operation operating operate".split()  # index sub-entry "Operation" names no heading (p. 535)
)
IRREGULAR = {"children": "child", "overheating": "overheat"}  # forms the "drop the s" rule misses
_LINK = re.compile(r"!?\[([^\]]*)\]\([^)]*\)")
_TAG = re.compile(r"<[^>]+>")
_IMAGE = re.compile(r"!\[[^\]]*\]\([^)]*\)\s*")
_SENTENCE = re.compile(r"(?<=[.!?])\s+(?=[A-Z])|<br>|\s\|\s")


def words(text):
    """Significant words of a text, lower case, plural s dropped."""
    text = _TAG.sub(" ", _LINK.sub(r" \1 ", text)).replace("`", " ")
    out = set()
    for w in re.findall(r"[a-z0-9]+", text.lower()):
        w = IRREGULAR.get(w, w)
        if len(w) > 3 and w.endswith("s"):
            w = w[:-1]
        if len(w) > 2 and w not in STOP:
            out.add(w)
    return out


_CLOSING = re.compile(r"[.!?]\s*\(→\s*$")


def context(line, start, previous=""):
    """The words before a link: the sentence (or table cell) that holds it.

    A reference that closes an item after its last sentence ("… immediately. (→P.488)") stands
    for the whole item, so it takes the item's text (up to the link). A link standing alone
    ("→P.488" under a heading) takes the line before it.
    """
    head = line[:start]
    if _CLOSING.search(head):
        before = re.split(r"<br>|\s\|\s", head)[-1].lstrip(" >#-")
    else:
        before = _SENTENCE.split(head)[-1]
    if before == head and previous.rstrip().endswith("\\"):
        # a hard line break: the line before is the same paragraph ("**Light bulbs …**\" +
        # "(Replacing method: P.429 …)", p. 12)
        before = previous.rstrip()[:-1].lstrip(" >#-") + " " + before
    if not words(before):
        before = previous.lstrip(" >#-") + " " + before
    return before


def labels_on_page(text, page, starts_here, title):
    """Headings a topic has on a page (and its title when it starts there); None without an anchor."""
    a = text.find(f'<a id="page-{page}"></a>')
    if a < 0:
        return None
    b = text.find(f'<a id="page-{page + 1}"></a>', a)
    part = text[a: b if b > 0 else len(text)]
    # an icon printed in front of a heading (troubleshooting, p. 532) is no word of it
    heads = [re.sub(r"^>?\s*#+\s*", "", _IMAGE.sub("", h)).strip() for h in re.findall(r"^>?\s*#{1,6} .*$", part, re.M)]
    return heads + ([title] if starts_here else [])


def choose(ctx, candidates, default, parent=""):
    """Topic a link means. candidates: [(path, labels, starts_here)] in manual order.

    parent: the item an indented list item belongs to (alphabetical index: "Light bulbs" ›
    "Replacing 429", p. 540). When the parent names the whole title of one topic starting on the
    page, that topic is meant. The parent's words are not mixed into the context otherwise: a
    group entry such as "Emergency, in case of" or "Multi-information display" would outvote
    the sub-entry's own words ("If you lose your keys", "Clock").

    The topic whose heading shares the most words with the context wins; on equal counts, the
    topic whose headings on the page together share more words ("lose your electronic keys":
    "If you lose your keys" + "When an electronic key is lost" over "If the electronic key does
    not operate properly"). A topic that only ends on the page must share half of a heading's
    words, or half of the context's: one general word ("engine" in "To prevent damaging the vehicle (M20A-FXS
    engine)") does not outvote the topic that starts there. With no such word, or a full tie between topics, the (last) topic
    starting on the page, else default.
    """
    if parent:
        pw = words(parent)
        named = [p for p, labels, starts in candidates if starts and labels and words(labels[-1]) and words(labels[-1]) <= pw]
        if len(named) == 1:
            return named[0]
    cw = words(ctx)
    scores = {}
    starting = any(starts for _, _, starts in candidates)
    for path, labels, starts in candidates:
        if starting and not starts:
            labels = [h for h in labels if 2 * len(words(h) & cw) >= min(len(words(h)), len(cw))]
        best_one = max((len(words(h) & cw) for h in labels), default=0)
        together = len(set().union(*(words(h) for h in labels)) & cw) if labels else 0
        scores[path] = (best_one, together)
    best = max(scores.values(), default=(0, 0))
    winners = [p for p, s in scores.items() if s == best]
    if best[0] and len(winners) == 1:
        return winners[0]
    starters = [p for p, _, starts in candidates if starts]
    return starters[-1] if starters else default
