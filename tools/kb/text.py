"""Plain-text helpers shared by the extraction tools."""

import re

# Private-use glyphs of the manual's symbol fonts and what they stand for.
SYMBOLS = {
    "\uf0ae": "→",  # Symbol: arrow in "(→P.34)"
    "\uf075": "▶",  # Wingdings3: "▶ Type A" marker
    "\uf06c": "●",  # Wingdings: bullet
    "\uf0b4": "×",  # Symbol: multiplication sign in "80.5 × 88.3 mm", "15 × 6 1/2J"
    "\uf0b7": "•",  # Symbol: bullet inside table cells
    "\uf0be": "—",  # Symbol: horizontal line used as a range dash in "1 — 6 mm"
}


# ZapfDingbats glyphs that some editions store as plain letters (PZ49X-9AQ47-EN) instead of the
# symbols themselves (PZ49X-12T06-EN).
DINGBATS = {"l": "●", "n": "■"}


def slugify(text: str) -> str:
    """Lower-case ASCII slug: 'Airbag manual on-off system' -> 'airbag-manual-on-off-system'."""
    text = text.replace("&", " and ")
    words = re.findall(r"[a-z0-9]+", text.lower())
    return "-".join(words)


def normalise(text: str, font: str = "") -> str:
    if font.startswith("ZapfDingbats"):
        text = "".join(DINGBATS.get(c, c) for c in text)
    for k, v in SYMBOLS.items():
        text = text.replace(k, v)
    return text


def join_lines(lines: list[str]) -> str:
    """Join wrapped lines of one paragraph, undoing line-end hyphenation.

    A trailing hyphen followed by a lower-case letter is a break inside a word
    ("posi-" + "tion"); before an upper-case letter or digit it is a real hyphen
    ("Forward-" + "Facing" is unusual, but "UN-" + "R129" must stay).
    """
    out = ""
    for raw in lines:
        line = raw.strip()
        if not line:
            continue
        anchor = re.match(r'(<a id="page-\d+"></a>) (\S.*)', line)
        if not out:
            out = line
        elif anchor and out.endswith("-") and not out.endswith(" -") and anchor[2][0].islower():
            # a word broken across a page turn: the page anchor goes before the joined word
            head, _, word = out[:-1].rpartition(" ")
            out = (head + " " if head else "") + anchor[1] + word + anchor[2]
        elif out.endswith("-") and not out.endswith(" -"):
            # lower-case continuation: a word broken at the line end; otherwise a real hyphen
            out = (out[:-1] if line[0].islower() else out) + line
        elif out.endswith("/"):
            out += line
        else:
            out += " " + line
    return re.sub(r"\s+", " ", out).strip()


def title_matches(line: str, title: str) -> bool:
    """Whether a printed title line is the table-of-contents title, or its first line when the
    title wraps; the wrap may break a word with a hyphen ("Energy monitor/con-" +
    "sumption screen")."""
    got, want = slugify(line), slugify(title)
    if not got:
        return False
    if want == got or want.startswith(got + "-") or got.startswith(want):
        return True
    return line.rstrip().endswith("-") and want.startswith(got)
