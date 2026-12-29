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
    "about vehicle vehicles system systems equipped display page see its your you".split()
)
IRREGULAR = {"children": "child"}  # plurals the "drop the s" rule misses
_LINK = re.compile(r"!?\[([^\]]*)\]\([^)]*\)")
_TAG = re.compile(r"<[^>]+>")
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


def context(line, start, previous=""):
    """The words before a link: the sentence (or table cell) that holds it.

    A link standing alone ("→P.488" under a heading) takes the line before it.
    """
    before = _SENTENCE.split(line[:start])[-1]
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
    heads = [re.sub(r"^>?\s*#+\s*", "", h) for h in re.findall(r"^>?\s*#{1,6} .*$", part, re.M)]
    return heads + ([title] if starts_here else [])


def choose(ctx, candidates, default):
    """Topic a link means. candidates: [(path, labels, starts_here)] in manual order.

    The topic whose heading shares the most words with the context wins; with no such word, or
    a tie between topics, the (last) topic starting on the page, else default.
    """
    cw = words(ctx)
    scores = {}
    for path, labels, _ in candidates:
        scores[path] = max((len(words(h) & cw) for h in labels), default=0)
    best = max(scores.values(), default=0)
    winners = [p for p, s in scores.items() if s == best]
    if best and len(winners) == 1:
        return winners[0]
    starters = [p for p, _, starts in candidates if starts]
    return starters[-1] if starters else default
