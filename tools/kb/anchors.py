"""Page anchors stay outside blocks of content.

A page anchor (`<a id="page-N"></a>`) never sits inside a paragraph, a list, a table or a box: it
is a line of its own between blocks. Where the page turns inside a block, the anchor goes on
its own line right before that block (owner's decision, 2026-12-25). The position is
approximate by design: a list, table or box that runs over a page turn stays whole and renders
correctly, and a link to the page lands at the start of the block where the page begins.

`hoist(body)` applies the rule to a topic body. It is idempotent, so `build.py relink` runs it
on every built topic, hand-edited ones included; `lint` reports a body it would change.
"""

import re

ANCHOR = r'<a id="page-\d+"></a>'
ANCHOR_RE = re.compile(ANCHOR)
ANCHOR_LINE = re.compile(rf"\s*({ANCHOR}\s*)+")
LIST_ITEM = re.compile(r"(\s*)(?:[-*+]|\d+\.)\s")
BOX_ANCHOR_LINE = re.compile(rf"(>\s*)+({ANCHOR}\s*)+")


def _strip(line):
    """Remove the anchors from one line of text, mending the text around them."""
    # a word hyphenated across the page turn ("his-" / anchor / "tory") is joined
    line = re.sub(rf"(\w)-{ANCHOR} ?([a-z])", r"\1\2", line)

    def mend(m):
        left, right = m[1] or "", m[2] or ""
        if not left or not right or left == ">" or right == "<":
            return left + right
        return left + " " + right

    return re.sub(rf"(\S)? *{ANCHOR} *(\S)?", mend, line)


def _chunks(lines):
    """Runs of non-blank lines."""
    out, cur = [], []
    for ln in lines:
        if ln.strip():
            cur.append(ln)
        elif cur:
            out.append(cur)
            cur = []
    if cur:
        out.append(cur)
    # anchor lines opening or closing a run stand apart ("<a id=…></a>" directly above "2. …")
    split = []
    for ch in out:
        head = []
        while len(ch) > 1 and ANCHOR_LINE.fullmatch(ch[0]):
            head.append(ch.pop(0))
        tail = []
        while len(ch) > 1 and ANCHOR_LINE.fullmatch(ch[-1]):
            tail.insert(0, ch.pop())
        split += ([head] if head else []) + [ch] + ([tail] if tail else [])
    return split


def _is_anchor_chunk(chunk):
    return all(ANCHOR_LINE.fullmatch(ln) for ln in chunk)


def _listy(chunk):
    return bool(LIST_ITEM.match(chunk[0]))


def _groups(chunks):
    """Blocks: a list is one block even when blank lines or a page anchor split its items."""
    groups = []  # [[chunk, ...]]
    pending = []  # anchor-only chunks waiting to see whether the block around them goes on
    for ch in chunks:
        if _is_anchor_chunk(ch):
            pending.append(ch)
            continue
        last = groups[-1] if groups else None
        cont = (
            last is not None
            and not _is_anchor_chunk(last[0])
            and _listy(last[0])
            and (_listy(ch) or ch[0].startswith((" ", "\t")))
        )
        if cont:
            last.extend(pending)
            last.append(ch)
        else:
            groups.extend([p] for p in pending)
            groups.append([ch])
        pending = []
    groups.extend([p] for p in pending)
    return groups


def hoist(body):
    """Move every page anchor that sits inside a block to its own line before that block."""
    out = []
    for group in _groups(_chunks(body.split("\n"))):
        if len(group) == 1 and _is_anchor_chunk(group[0]):
            if out and _is_anchor_chunk(out[-1]):
                out[-1] = out[-1] + group[0]  # anchors of consecutive pages stay together
            else:
                out.append(list(group[0]))
            continue
        found, block = [], []
        rejoin = False
        for ch in group:
            if _is_anchor_chunk(ch):
                found += ANCHOR_RE.findall("\n".join(ch))
                rejoin = bool(block)  # the list items on either side close up again
                continue
            lines = []
            for ln in ch:
                ids = ANCHOR_RE.findall(ln)
                if not ids:
                    lines.append(ln)
                    continue
                found += ids
                if ANCHOR_LINE.fullmatch(ln) or BOX_ANCHOR_LINE.fullmatch(ln):
                    continue  # an anchor on its own line inside the block: the line goes
                lines.append(_strip(ln))
            # a box line left empty twice in a row ("> anchor" removed between two ">" lines)
            lines = [ln for k, ln in enumerate(lines) if not (ln.strip() == ">" and k and lines[k - 1].strip() == ">")]
            if lines and rejoin and LIST_ITEM.match(lines[0]):
                block[-1].extend(lines)
            elif lines:
                block.append(lines)
            rejoin = False
        if found:
            if out and _is_anchor_chunk(out[-1]):
                out[-1] = out[-1] + found
            else:
                out.append(found)
        out.extend(block)
    return "\n\n".join("\n".join(ch) for ch in out)
