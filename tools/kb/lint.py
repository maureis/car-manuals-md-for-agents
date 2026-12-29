"""Checks on a topic's Markdown for line-joining mistakes the page reader is known to make.

Each finding is (page, message). Run after every draft and fix the cause in the reader when
it is systematic; a finding that is correct as printed is noted on the review page.
"""

import re

from kb import anchors

ANCHOR = re.compile(r'<a id="page-(\d+)"></a>')


def check(text):
    out = []
    for m in anchors.ANCHOR_RE.finditer(text):
        line = text[text.rfind("\n", 0, m.start()) + 1 : text.find("\n", m.end())]
        if not anchors.ANCHOR_LINE.fullmatch(line):
            out.append((int(re.search(r"\d+", m[0])[0]), f"page anchor inside a block: {line.strip()[:70]}"))
    page = None
    lines = text.split("\n")
    prev, prev_nonblank = "", ""
    for line in lines:
        m = ANCHOR.search(line)
        if m:
            page = int(m[1])
        bare = re.sub(r"^(> ?)+", "", line).strip()
        if bare.startswith("#"):
            heading = bare.lstrip("#").strip()
            if heading.count("(") > heading.count(")"):
                out.append((page, f"heading cut in two: {bare[:70]}"))
        rest_of_heading = re.match(r"\*\*[^*]*\)\*\*$", bare) and "(" not in bare  # "**braking)**"
        after_heading = prev_nonblank.startswith("###")  # ■ headings wrap; a ▶ line under a ## heading is its own
        if after_heading and (re.match(r"\*\*[a-z]", bare) or rest_of_heading):
            out.append((page, f"bold line looks like the rest of a heading: {bare[:70]}"))
        prev_bare = re.sub(r"^(> ?)+", "", prev).strip()
        brand = re.match(r"[a-z]+[A-Z]", bare)  # "iPhone", "eCall": a name printed in lower case
        starts_low = re.match(r"[a-z]", bare) and not bare.startswith("http") and not brand
        if starts_low and prev_bare == "" and not prev_nonblank.endswith("\\") and not ANCHOR.fullmatch(prev_nonblank.strip()):
            out.append((page, f"paragraph starts in lower case (split sentence?): {bare[:70]}"))
        if line.strip():
            prev_nonblank = re.sub(r"^(> ?)+", "", line).strip()
        prev = line
    return out
