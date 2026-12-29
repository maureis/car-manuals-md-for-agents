"""Read a manual set in one column with drawn frames (Toyota multimedia manuals, 2026 layout)
straight into topic Markdown. Chosen by `"reader": "single-column"` in manual.json.

What this layout guarantees, and the reader relies on:

- every topic starts on a page of its own, so a topic is a page range;
- every page reference is a link in the PDF, so link targets are read, not guessed;
- figures stand in a frame of four dark hairlines, icons are small raster pictures in the text;
- tables are drawn with black rules, INFORMATION / WARNING / NOTICE boxes with grey or pink ones.

Every character goes to its container (table cell, box or page) by position; the lines of a
container are built from there, so the PDF's own grouping of text does not matter.
"""

import re
from collections import Counter
from dataclasses import dataclass, field

import pymupdf

HEADER_Y, FOOTER_Y, TAB_X = 30, 568, 395  # running header, page number, chapter tab
ICON_MAX = (62, 26)  # pt: larger raster pictures are figures of their own
TERMINAL = (".", ":", "!", "?", ".)")
ALERT = {"INFORMATION": "NOTE", "WARNING": "CAUTION", "NOTICE": "WARNING"}


@dataclass
class Char:
    c: str
    x0: float
    x1: float
    link: int = 0  # target page of the PDF link under the character
    raw: str = ""  # Markdown standing for an icon or a boxed letter


@dataclass
class Line:
    chars: list
    y: float  # baseline
    size: float
    bold: bool
    color: int
    page: int
    limit: float = 377  # right margin the line could have reached
    top: float = 0

    @property
    def x0(self):
        return next((c.x0 for c in self.chars if c.c.strip() or c.raw), self.chars[0].x0)

    @property
    def x1(self):
        return max(c.x1 for c in self.chars if c.c.strip() or c.raw)

    @property
    def text(self):
        return "".join("\ufffc" if c.raw else c.c for c in self.chars).strip()


@dataclass
class Block:
    kind: str  # h1 h2 h3 h4 marker step bullet legend text icon footnote note link figure table box anchor
    x: float  # left edge of the block, marker included
    page: int = 0
    text_x: float = 0  # where its text starts
    paras: list = field(default_factory=list)  # runs of characters; later ones follow a line break
    last: object = None
    num: str = ""
    obj: object = None
    top: float = 0
    keep: bool = False  # a figure that stays on the level of the block before it


# ---------------------------------------------------------------- page geometry

def _near(color, want, tol=0.03):
    return color is not None and all(abs(a - b) < tol for a, b in zip(color, want))


BLACK, DARK, GREY, PINK = (0, 0, 0), (0.137, 0.122, 0.125), (0.74, 0.74, 0.75), (0.94, 0.36, 0.63)


def _rules(drawings, color, widths):
    """Straight horizontal and vertical lines of one colour: ([(y, x0, x1)], [(x, y0, y1)])."""
    hs, vs = [], []
    for d in drawings:
        if d["type"] != "s" or not _near(d.get("color"), color) or not widths[0] <= (d.get("width") or 0) <= widths[1]:
            continue
        for it in d["items"]:
            if it[0] != "l":
                continue
            p, q = it[1], it[2]
            if abs(p.y - q.y) < 0.3 and abs(p.x - q.x) > 1:
                hs.append((p.y, min(p.x, q.x), max(p.x, q.x)))
            elif abs(p.x - q.x) < 0.3 and abs(p.y - q.y) > 1:
                vs.append((p.x, min(p.y, q.y), max(p.y, q.y)))
    return hs, vs


def frames(drawings):
    """Figure frames and boxed letters: four dark hairlines closing a rectangle."""
    hs, vs = _rules(drawings, DARK, (0.05, 0.6))
    out = []
    for y, x0, x1 in hs:
        for y2, a0, a1 in hs:
            if y2 - y < 9 or abs(a0 - x0) > 1 or abs(a1 - x1) > 1:
                continue
            side = lambda x: any(abs(v[0] - x) < 1 and abs(v[1] - y) < 1 and abs(v[2] - y2) < 1 for v in vs)
            if side(x0) and side(x1):
                out.append(pymupdf.Rect(x0, y, x1, y2))
    return out


def tables(drawings):
    """Tables drawn with black rules: [(rect, [cell (row, col, rows, cols, rect)], header row?)]."""
    hs, vs = _rules(drawings, BLACK, (0.6, 0.8))
    segs = [pymupdf.Rect(x0, y, x1, y) for y, x0, x1 in hs] + [pymupdf.Rect(x, y0, x, y1) for x, y0, y1 in vs]
    groups = []
    for s in segs:
        s = s + (-1, -1, 1, 1)
        hit = [g for g in groups if any(s.intersects(t) for t in g)]
        groups = [g for g in groups if g not in hit] + [[t for g in hit for t in g] + [s]]
    fills = [d["rect"] for d in drawings if _near(d.get("fill"), (0.82, 0.83, 0.83)) and d["type"] != "s"]
    out = []
    for g in groups:
        rect = pymupdf.Rect(g[0])
        for s in g:
            rect |= s
        if rect.width < 40 or rect.height < 10:
            continue
        mine_h = [h for h in hs if rect.y0 <= h[0] <= rect.y1 and h[1] < rect.x1 and h[2] > rect.x0]
        mine_v = [v for v in vs if rect.x0 <= v[0] <= rect.x1 and v[1] < rect.y1 and v[2] > rect.y0]
        uniq = lambda vals: [v for i, v in enumerate(sorted(vals)) if i == 0 or v - sorted(vals)[i - 1] > 2]
        xs, ys = uniq([v[0] for v in mine_v]), uniq([h[0] for h in mine_h])
        rows, cols = len(ys) - 1, len(xs) - 1
        wall = lambda x, y: any(abs(v[0] - x) < 2 and v[1] <= y <= v[2] for v in mine_v)
        floor = lambda y, x: any(abs(h[0] - y) < 2 and h[1] <= x <= h[2] for h in mine_h)
        seen, cells = set(), []
        for r in range(rows):
            for c in range(cols):
                if (r, c) in seen:
                    continue
                cs = rs = 1
                my, mx = (ys[r] + ys[r + 1]) / 2, (xs[c] + xs[c + 1]) / 2
                while c + cs < cols and not wall(xs[c + cs], my):
                    cs += 1
                while r + rs < rows and not floor(ys[r + rs], mx):
                    rs += 1
                seen |= {(r + i, c + j) for i in range(rs) for j in range(cs)}
                cells.append((r, c, rs, cs, pymupdf.Rect(xs[c], ys[r], xs[c + cs], ys[r + rs])))
        head = any(abs(f.y0 - ys[0]) < 2 and abs(f.y1 - ys[1]) < 2 and f.width > 20 for f in fills)
        out.append((rect, cells, head, [round(x) for x in xs]))
    return out


def boxes(drawings):
    """[(rect of the head or None, rect of the body)] of the INFORMATION / WARNING / NOTICE boxes."""
    sides = []
    for color in (GREY, PINK, (0.96, 0.68, 0.8)):
        _, vs = _rules(drawings, color, (0.3, 0.8))
        for x, y0, y1 in vs:
            right = [v for v in vs if v[0] > x + 100 and abs(v[1] - y0) < 1 and abs(v[2] - y1) < 1]
            if right:
                sides.append(pymupdf.Rect(x, y0, min(v[0] for v in right), y1))
    sides.sort(key=lambda r: r.y0)
    heads = [d["rect"] for d in drawings if d["type"] != "s" and d.get("fill") and 18 < d["rect"].height < 24 and d["rect"].width > 100]
    out, used = [], []
    for s in sides:
        if any(abs(s.y0 - h.y0) < 1.5 and abs(s.y1 - h.y1) < 1.5 for h in heads):
            continue
        head = next((h for h in heads if abs(h.y1 - s.y0) < 1.5 and abs(h.x0 - s.x0) < 2), None)
        out.append((pymupdf.Rect(head) if head else None, s))
        used.append(head)
    return out


def page_refs(page):
    """[(rect, target page)] of the printed page references: the PDF's links inside the document,
    without the links from a footnote mark ("*1", "(1)") to its note or from a step number to the
    step: their number is not the page they open."""
    out = []
    for k in page.get_links():
        if k["kind"] not in (pymupdf.LINK_GOTO, pymupdf.LINK_NAMED) or k.get("page", -1) < 0:
            continue
        r = k["from"]
        num = re.findall(r"\d+", page.get_text("text", clip=r))
        if num and int(num[-1]) != k["page"] + 1:
            continue
        out.append((r, k["page"] + 1))
    return out


# ---------------------------------------------------------------- characters and lines

class Page:
    def __init__(self, doc, pno):
        self.no = pno
        page = doc[pno - 1]
        self.page = page
        drawings = page.get_drawings()
        closed = frames(drawings)
        self.letters = [f for f in closed if f.width < 14]
        self.figures = [f for f in closed if f.width > 30 and f.height > 20]
        self.figures = [f for f in self.figures if not any(o != f and o.contains(f) for o in self.figures)]
        dark = [d["rect"] for d in drawings if d["type"] != "s" and d.get("fill") and max(d["fill"]) < 0.2]
        self.figures += [r for r in dark if r.width > 60 and r.height > 20 and not self._in_figure(r)]  # a vector badge, p. 272
        cells = [c[4] for t in tables(drawings) for c in t[1]]
        self.icons = []
        seen = {}
        for im in page.get_image_info(hashes=True):
            r = pymupdf.Rect(im["bbox"])
            seen[tuple(round(v) for v in r)] = (r, im["digest"].hex()[:10])
        for r, digest in seen.values():
            if r.y1 < HEADER_Y or r.x0 > TAB_X or any((f + (-2, -2, 2, 2)).contains(r) for f in self.figures):
                continue
            if (r.width > ICON_MAX[0] or r.height > ICON_MAX[1]) and not any(c.contains(r) for c in cells):
                self.figures.append(r)
            else:
                self.icons.append((r, digest))
        for d in drawings:  # a symbol drawn as vectors on a tinted square in a table cell, p. 9
            r = d["rect"]
            if d["type"] != "s" and 24 < r.width < 40 and 18 < r.height < 40 and any(c.contains(r) for c in cells) \
                    and not any(i.intersects(r) for i, _ in self.icons):
                self.icons.append((r, "vector"))
        # an icon printed in pieces, or twice at one spot, is one icon
        whole = []
        for r, digest in sorted(self.icons, key=lambda t: -t[0].get_area()):
            if not any((o + (-1, -1, 1, 1)).contains(r) for o, _ in whole):
                whole.append((r, digest))
        self.icons = whole
        self.tables = [t for t in tables(drawings) if not self._in_figure(t[0])]
        self.boxes = [b for b in boxes(drawings) if not self._in_figure(b[1])]
        self.bars = [(d["rect"], "h1" if _near(d["fill"], (0.5, 0.51, 0.52)) else "h2")
                     for d in drawings if d["type"] != "s" and d["rect"].width > 200 and 14 < d["rect"].height < 60
                     and (_near(d.get("fill"), (0.5, 0.51, 0.52)) or _near(d.get("fill"), GREY))]
        hs, vs = _rules(drawings, (0.5, 0.51, 0.52), (0.1, 8))
        for x, y0, y1 in vs:  # white bar closed by a rule on the right, opened by a grey block
            if x > 300 and 14 < y1 - y0 < 60:
                self.bars.append((pymupdf.Rect(min((h[1] for h in hs if abs(h[0] - y0) < 1), default=42), y0, x, y1), "h3"))
        # numbers in print order: down the page, icons and figures together
        order = sorted([(r, None) for r in self.figures] + self.icons, key=lambda t: (round(t[0].y0 / 6), t[0].x0))
        self.index = {tuple(r): i + 1 for i, (r, _) in enumerate(order)}
        self.digest = {self.index[tuple(r)]: d for r, d in order}
        self.rect_of = {self.index[tuple(r)]: r for r, _ in order}
        self.frags = self._fragments()

    def _in_figure(self, r):
        return any((f + (-2, -2, 2, 2)).contains(r) for f in self.figures)

    def _fragments(self):
        """[(container key, Line)] pieces of text lines, split where the container changes."""
        links = page_refs(self.page)
        out = []
        for b in self.page.get_text("rawdict")["blocks"]:
            for ln in b.get("lines", []):
                if abs(ln["dir"][0] - 1) > 0.01:
                    continue
                run, key = None, None
                for s in ln["spans"]:
                    if s["size"] < 2:
                        continue
                    for ch in s["chars"]:
                        r = pymupdf.Rect(ch["bbox"])
                        mx, my = (r.x0 + r.x1) / 2, ch["origin"][1] - s["size"] * 0.3
                        if my < HEADER_Y or ch["origin"][1] > FOOTER_Y + 10 and s["size"] > 11 or mx > TAB_X:
                            continue
                        p = pymupdf.Point(mx, my)
                        if any(f.contains(p) for f in self.figures):
                            continue
                        k = self._container(p) if ch["c"].strip() or key is None else key
                        if run is None or k != key:
                            run, key = Line([], 0, 0, True, 0, self.no), k
                            out.append((key, run))
                        c = Char({"\xa0": " ", "＜": "<", "＋": "+", "：": ": "}.get(ch["c"], ch["c"]), r.x0, r.x1)
                        c.link = next((t for q, t in links if (q + (-0.5, -1, 0.5, 1)).contains(p)), 0)
                        if any(l.contains(p) for l in self.letters) and ch["c"].strip():
                            c.raw = f"`{ch['c']}`"
                        run.chars.append(c)
                        if s["size"] >= run.size and ch["c"].strip() and "Symbols" not in s["font"] and not c.raw:
                            if s["size"] > run.size or not run.y:
                                run.y, run.size, run.color = ch["origin"][1], s["size"], s["color"]
                        if ch["c"].strip() and "Symbols" not in s["font"] and ch["c"] not in "∨＋" and not c.raw and "Bold" not in s["font"] and not (s["flags"] & 1):
                            run.bold = False
                        if not run.top:
                            run.top = ch["origin"][1]
        out = [(k, l) for k, l in out if any(c.c.strip() for c in l.chars)]
        # a caption over a figure in the right half ("▶ 8-inch display") goes with the figure
        out = [(("side",) if k == ("page",) and l.x0 > 200 and l.text.startswith("▶") else k, l) for k, l in out]
        for _, l in out:
            l.y = l.y or l.top  # a line of symbols only
            l.size = l.size or 9
        for r, _ in self.icons:
            mid = pymupdf.Point((r.x0 + r.x1) / 2, (r.y0 + r.y1) / 2)
            c = Char("", r.x0, r.x1, raw=f"{{{{fig:{self.no}:{self.index[tuple(r)]}}}}}")
            line = Line([c], r.y1 - 3, 0, True, 0, self.no)
            out.append((self._container(mid), line))
        return out

    def _container(self, p):
        for i, (_, cells, _, _) in enumerate(self.tables):
            for j, cell in enumerate(cells):
                if cell[4].contains(p):
                    return ("table", i, j)
        for i, (head, body) in enumerate(self.boxes):
            if head and head.contains(p):
                return ("head", i)
            if body.contains(p):
                return ("box", i)
        return ("page",)

    def lines(self, key):
        """Text lines of a container, top to bottom, icons set into the line they stand on."""
        out = []
        frags = sorted((l for k, l in self.frags if k == key), key=lambda l: (l.size == 0, l.y))
        for f in frags:
            if f.size == 0:  # icon: the text line at its height
                mid = f.y - 4
                host = min((l for l in out if abs(l.y - 3.5 - mid) < 7), key=lambda l: abs(l.y - 3.5 - mid), default=None)
            else:
                host = next((l for l in out if abs(l.y - f.y) < 3 and (l.x1 <= f.x0 + 2 or f.x1 <= l.x0 + 2)), None)
            if host is None:
                f.size = f.size or 10
                out.append(f)
                continue
            host.chars = sorted([(c.x0, i, c) for i, c in enumerate(host.chars + f.chars)], key=lambda t: t[:2])
            host.chars = [c for _, _, c in host.chars]
            if f.size:
                host.bold = host.bold and f.bold
                if f.size > host.size:
                    host.size, host.y = f.size, f.y
        out.sort(key=lambda l: l.y)
        return out


# ---------------------------------------------------------------- blocks

def _strip(chars):
    a, b = 0, len(chars)
    while a < b and not (chars[a].c.strip() or chars[a].raw):
        a += 1
    while b > a and not (chars[b - 1].c.strip() or chars[b - 1].raw):
        b -= 1
    return chars[a:b]


def classify(line, bars):
    """(kind, number of leading characters that are the marker, number)."""
    t = line.text
    mid = pymupdf.Point(line.x0 + 2, line.y - 3)
    bar = next((k for r, k in bars if r.contains(mid)), None)
    if bar:
        return bar, 0, ""
    chars = _strip(line.chars)
    if t.startswith("■"):
        return "h4", 1, ""
    if t.startswith("▶"):
        return "marker", 1, ""
    if t.startswith("●"):
        return "bullet", 1, ""
    if t.startswith("•"):
        return "bullet", 1, ""
    m = re.match(r"(\d{1,2})\.? ", t)
    if m and (line.bold and not t.startswith(m[1] + ".") and line.color in (0, 0x58595B) or re.match(r"\d{1,2}\. ", t)) and len(t) > len(m[0]):
        return "step", len(m[1]) + ("." in m[0]), m[1]
    if chars[0].raw.startswith("`"):
        return "legend", 0, ""
    if re.match(r"\*\d+ :", t):  # "*1: …" is a remark standing in the text (p. 146)
        return "footnote", 0, ""
    if re.match(r"\(\d\) ", t) and chars[0].x1 - chars[0].x0 < 2.7:
        return "note", 0, ""  # the small "(1)" of a table note
    if t == "Related Links" and line.bold:
        return "related", 0, ""
    if line.bold and line.size > 10.8:
        return "h3", 0, ""  # white bar with a grey block
    if chars[0].raw or re.match(r"(\[[^\]]*\]/?)+ ?: |[^.:()]{2,60} : ", t):
        return "icon", 0, ""  # an entry opened by an icon or a button name ("[Go] : …")
    return "text", 0, ""


def ends(text):
    return text.endswith(TERMINAL) or bool(re.search(r"P\. ?\d+(, \d+)*\)$|\*\d$", text))


def _early(prev, line):
    """The print starts a new line although the next word would have fitted on the one before."""
    if not (ends(prev.text) or line.text[:1].isupper() or line.text[:1] in "\"["):
        return False
    chars = _strip(line.chars)
    n = next((i for i, c in enumerate(chars) if c.c == " "), len(chars) - 1)
    return prev.limit - prev.x1 > chars[n].x0 - chars[0].x0 + 6


def group(lines, bars=(), cell=False):
    """Lines of one container into blocks (paragraphs, list items, headings)."""
    out = []
    related = False
    for ln in lines:
        kind, skip, num = classify(ln, bars)
        chars = _strip(_strip(ln.chars)[skip:])
        if not chars:
            continue
        cur = out[-1] if out else None
        prev = cur.last if cur else None
        if cur and kind in ("text", "icon", "h1", "h2", "h3") and prev is not None and prev.page == ln.page:
            dy = ln.y - prev.y
            size = max(ln.size, prev.size)
            icon = any(c.raw.startswith("{{") for c in ln.chars + prev.chars)
            tight = dy < 1.42 * size or kind == cur.kind and any(  # a title of two lines
                q.contains(pymupdf.Point(ln.x0 + 2, ln.y - 3)) and q.contains(pymupdf.Point(prev.x0 + 2, prev.y - 3)) for q, _ in bars)
            loose = icon and dy < 2.1 * size and not ends(prev.text)
            if kind == "icon" and cur.kind == "icon" and re.search(r"^[^:]{0,30} ?: ", ln.text):
                tight = loose = False  # the next entry
            aligned = cell and cur.kind == "text" or abs(ln.x0 - cur.text_x) < 2.5 or cur.kind in ("h1", "h2", "h3") or (cur.kind in ("footnote", "note") and ln.x0 > cur.x + 2)
            heads = ("h1", "h2", "h3")
            same = (kind == cur.kind) if kind in heads or cur.kind in heads else cur.kind != "related"
            if same and aligned and (tight or loose) and abs(ln.size - prev.size) < 0.6 and not (kind == "icon" and prev.text and ends(prev.text)):
                if cur.kind == "h4" and not ln.bold:
                    pass
                elif cur.kind == "link" and [c.link for c in chars][:1] != [c.link for c in _strip(prev.chars)][-1:]:
                    pass
                else:
                    if kind not in heads and _early(prev, ln):
                        cur.paras.append([chars])
                    else:
                        cur.paras[-1].append(chars)
                    cur.last = ln
                    continue
        if kind == "related":
            related = True
        elif related and kind == "text" and chars[0].link:
            kind = "link"
        else:
            related = False
        b = Block(kind, ln.x0, ln.page, chars[0].x0, [[chars]], ln, num, top=ln.y - ln.size)
        if kind == "legend":
            b.text_x = next((c.x0 for c in chars[1:] if c.c.strip() or c.raw), chars[0].x0)
        if kind == "bullet" and ln.text.startswith("•"):
            b.num = "•"
        out.append(b)
    return out


# ---------------------------------------------------------------- text

class Text:
    """Joins wrapped lines and writes characters as Markdown."""

    def __init__(self, doc, target, figure):
        self.target, self.figure = target, figure
        self.joins = {}  # hyphenated line ends joined or kept: reviewed by eye
        words = " ".join(re.sub(r"-\n", "-\n ", p.get_text()) for p in doc)
        self.count = Counter(re.findall(r"[A-Za-z]+(?:-[A-Za-z]+)*(?![A-Za-z-])", words))
        self.vocab = set(self.count)
        self.vocab.add("mid-range")  # "mid-" / "range", p. 95: the hyphen is part of the word
        self.vocab |= {w.lower() for w in self.vocab}

    def join(self, lines):
        out = []
        for chars in lines:
            chars = _strip(chars)
            if out:
                a = "".join(c.c for c in out[-30:])
                b = "".join(c.c for c in chars[:30])
                left, right = re.search(r"([A-Za-z-]+)-$", a), re.match(r"[A-Za-z-]+", b)
                if left and right and not out[-1].raw:
                    one, two = left[1] + right[0], f"{left[1]}-{right[0]}"
                    known = lambda w: w in self.vocab or w.lower() in self.vocab
                    keep = known(two) and (not known(one) or self.count[two] > 5 * self.count[one] > 0) or (right[0][0].isupper() and not left[1].isupper() and not known(one))
                    self.joins[(two, one)] = "kept" if keep else ("joined" if known(one) else "joined, unknown word")
                    if not keep:
                        out.pop()
                elif not a.endswith(("/", "-")) and not re.search(r"https?://\S*$", "".join(c.c for c in out[-120:])):
                    out.append(Char(" ", 0, 0, link=out[-1].link if out[-1].link == chars[0].link else 0))
            out += chars
        return out

    def md(self, chars, html=False):
        out, i = "", 0
        while i < len(chars):
            j = i
            while j < len(chars) and chars[j].link == chars[i].link:
                j += 1
            piece = self._plain(chars[i:j], html)
            piece = self._link(piece, chars[i].link, html) if chars[i].link else piece
            if not html and piece.startswith("(") and out.endswith("]"):
                piece = "\\" + piece  # "[Link key](1)" is no link
            out += piece
            i = j
        out = re.sub(r"[ \t]+", " ", out).strip()
        out = re.sub(r"(\)|>) \]", r"\1]", out)
        out = re.sub(r"\s*\.{3,}[\s.]*(?=\[|<a )", " ", out)  # leader dots
        out = re.sub(r"\[ ?(!\[[^\]]*\]\([^)]*\)|<img [^>]*>) ?\]", r"[\1]", out)  # "[icon ]"
        out = re.sub(r"(`[A-Z]`) (?=[.,;:)])", r"\1", out)
        return out

    def _plain(self, chars, html):
        out = ""
        for c in chars:
            if c.raw.startswith("{{"):
                name, alt = self.figure(*map(int, re.findall(r"\d+", c.raw)))
                if alt.startswith("`"):  # a boxed letter printed as a picture
                    out += f" <code>{alt.strip('`')}</code> " if html else f" {alt} "
                    continue
                img = f'<img src="figures/{name}" alt="{alt}">' if html else f"![{alt}](figures/{name})"
                out += img if out.endswith("[") else f" {img} "
            elif c.raw:
                out += f" <code>{c.c}</code> " if html else f" {c.raw} "
            elif c.c in "<>&":
                out += {"<": "&lt;", ">": "&gt;", "&": "&amp;" if html else "&"}[c.c]
            elif c.c == "(" and not html and out.endswith("]"):
                out += "\\("  # "[Link key](1)" and "[icon](increase)" are no links
            elif c.c in "*_\\|" and not html:
                out += "\\" + c.c
            else:
                out += c.c
        return out

    def _link(self, piece, page, html):
        href = self.target(page)
        make = (lambda t: f'<a href="{href}">{t}</a>') if html else (lambda t: f"[{t}]({href})")
        if "→" in piece or re.fullmatch(r"[\s,]*(P\. ?)?\d+[\s,)]*", piece):
            return re.sub(r"(P\. ?)?\d+(?=\D*$)", lambda m: make(m[0]), piece)
        lead, body, tail = re.match(r"(\s*)(.*?)(\s*)$", piece).groups()
        return lead + make(body) + tail


# ---------------------------------------------------------------- pages to Markdown

def _side_figure(rect):
    return rect.x0 > 200


def read_page(pg):
    """Blocks of one page in reading order, its footnotes apart: (blocks, footnotes)."""
    lines = pg.lines(("page",))
    for ln in lines:
        beside = [f.x0 for f in pg.figures if _side_figure(f) and f.y0 - 4 < ln.y < f.y1 + 8]
        ln.limit = min(beside) - 9 if beside else 374
    blocks = group(lines, pg.bars)
    notes = [b for b in blocks if b.kind == "footnote"]
    blocks = [b for b in blocks if b.kind != "footnote"]
    for i, (rect, cells, head, xs) in enumerate(pg.tables):
        blocks.append(Block("table", rect.x0 + 1, pg.no, obj=(pg, i), top=rect.y0))
    for i, (head, body) in enumerate(pg.boxes):
        inner = pg.lines(("box", i))
        for ln in inner:
            ln.limit = body.x1 - 4
        label = " ".join(l.text for l in pg.lines(("head", i))) if head else ""
        blocks.append(Block("box", body.x0, pg.no, obj=(label, group(inner)), top=(head or body).y0))
    blocks.sort(key=lambda b: b.top)
    side = group(pg.lines(("side",)))
    for f in sorted(pg.figures, key=lambda f: f.y0):
        fig = Block("figure", f.x0, pg.no, obj=(pg.no, pg.index[tuple(f)]), top=f.y0, keep=_side_figure(f))
        lim = f.y0 + (5 if fig.keep else 0)
        at = next((k for k, b in enumerate(blocks) if b.top > lim), len(blocks))
        # beside the first entry of a legend, or beside a lead line: the picture opens the group
        if fig.keep and at and f.y0 - blocks[at - 1].top < 16:
            b = blocks[at - 1]
            if b.kind in ("legend", "icon") or b.kind == "text" and b.last.bold and b.last.text.startswith("["):
                at -= 1
        captions = [b for b in side if fig.keep and 0 < f.y0 - b.top < 22]
        for b in captions:
            b.top, b.keep = f.y0, True
        blocks[at:at] = captions + [fig]
    return blocks, notes


class Writer:
    def __init__(self, text):
        self.t = text
        self.flags = []

    def para(self, b, pad, html=False):
        parts = [self.t.md(self.t.join(p), html) for p in b.paras]
        return ("<br>" if html else "\\\n" + pad).join(parts)

    def cell(self, pg, i, j, html):
        rect = pg.tables[i][1][j][4]
        lines = pg.lines(("table", i, j))
        for ln in lines:
            ln.limit = rect.x1 - 3
        out = []
        for b in group(lines, cell=True):  # centred lines have no common left edge
            mark = {"bullet": b.num or "●", "h4": "■", "marker": "▶"}.get(b.kind, b.num)
            out.append((mark + " " if mark else "") + self.para(b, "", html).replace("\\\n", "<br>"))
        return "<br>".join(out)

    def table(self, parts):
        """One table; several parts when it runs on over a page turn without a new header row."""
        head = parts[0][0].tables[parts[0][1]][2]
        spans = any(c[2] > 1 or c[3] > 1 for pg, i in parts for c in pg.tables[i][1])
        html = spans or not head
        rows = []
        for pg, i in parts:
            cells = pg.tables[i][1]
            for r in range(max(c[0] for c in cells) + 1):
                rows.append([(c[2], c[3], self.cell(pg, i, j, html)) for j, c in enumerate(cells) if c[0] == r])
        if not html:
            out = ["| " + " | ".join(c[2] for c in row) + " |" for row in rows]
            out.insert(1, "|" + "---|" * len(rows[0]))
            return out
        out = ["<table>"]
        for row in rows:
            attrs = lambda rs, cs: (f' rowspan="{rs}"' if rs > 1 else "") + (f' colspan="{cs}"' if cs > 1 else "")
            out.append("<tr>" + "".join(f"<td{attrs(rs, cs)}>{t}</td>" for rs, cs, t in row) + "</tr>")
        return out + ["</table>"]

    def box(self, label, blocks):
        return [f"> [!{ALERT[label]}]", f"> **{label}**", ">"] + ["> " + l if l else ">" for l in self.blocks(blocks, 4).split("\n")]

    def blocks(self, blocks, base=3):
        """Markdown of a run of blocks. Items nest by the printed indent."""
        out = []  # [(text, tight: no blank line before it)]
        stack = []  # open items: (kind, text_x, pad)
        level = base  # heading level of a "■" heading
        prev = None
        held = None  # list kind the last item belonged to at each pad
        for b in blocks:
            if b.kind == "anchor":
                out.append((b.obj, False))
                continue
            if b.kind in ("h1", "h2", "h3", "h4", "related", "box", "footnote", "note"):
                if b.kind != "note":
                    stack = []
            elif not b.keep:
                while stack and b.x < stack[-1][1] - 3.5:
                    stack.pop()
            pad = stack[-1][2] if stack else ""
            tight = False
            if b.kind in ("h1", "h2", "h3"):
                level = 4 if b.kind == "h3" else 3
                text = "#" * int(b.kind[1]) + " " + self.para(b, "").replace("\\\n", " ")
            elif b.kind == "h4":
                text = "#" * level + " " + self.para(b, "").replace("\\\n", " ")
            elif b.kind == "marker":
                text = pad + "**" + self.para(b, pad) + "**"
            elif b.kind == "related":
                text = "**Related Links**"
            elif b.kind == "link":
                text, tight = "- " + self.para(b, "  "), prev is not None and prev.kind == "link"
                pad = ""
            elif b.kind in ("step", "bullet"):
                mark = f"{b.num}." if b.kind == "step" else "-"
                inner = pad + " " * (len(mark) + 1)
                text = f"{pad}{mark} " + self.para(b, inner)
                tight = prev is not None and prev.kind in ("step", "bullet")
                stack.append((b.kind, b.text_x, inner))
            elif b.kind == "legend" or b.kind == "icon" and not (stack and stack[-1][0] == "legend"):
                text = pad + self.para(b, pad)
                stack.append((b.kind, b.text_x if b.kind == "legend" else b.x, pad))
            elif b.kind in ("text", "icon") and stack and stack[-1][0] in ("legend", "icon") and prev.kind in ("legend", "icon", "text"):
                last, _ = out.pop() if not out[-1][0].startswith("<a id") else (None, None)
                body = self.para(b, pad)
                if last is None:  # the entry runs on after a page turn
                    k = len(out) - 1
                    while out[k][0].startswith("<a id"):
                        k -= 1
                    out[k] = (out[k][0] + "\\\n" + pad + body, out[k][1])
                    prev = b
                    continue
                out.append((last + "\\\n" + pad + body, _))
                prev = b
                continue
            elif b.kind == "figure":
                name, alt = self.t.figure(*b.obj)
                text = f"{pad}![{alt}](figures/{name})"
            elif b.kind == "table":
                text = "\n".join(pad + l for l in self.table(b.obj if isinstance(b.obj, list) else [b.obj]))
            elif b.kind == "box":
                text = "\n".join(self.box(*b.obj))
            else:
                text = pad + self.para(b, pad)
                if b.last.bold and "\n" not in text:  # a lead line ("[+] switch")
                    text = f"{pad}**{text[len(pad):]}**"
            out.append((text, tight))
            prev = b
        md = ""
        for text, tight in out:
            md += ("" if not md else "\n" if tight and not md.endswith("</a>") else "\n\n") + text
        return md


def continues(a, b):
    """A paragraph or item going on after a page turn: no full stop before, lower case after."""
    if a.kind not in ("text", "bullet", "step", "legend") or b.kind != "text" or not a.last:
        return False
    return not ends(a.last.text) and (b.last is not None and "".join(c.c for c in b.paras[0][0])[:1].islower()) and abs(a.last.size - b.last.size) < 0.6


def flow(pages, flags):
    """Blocks of consecutive pages, joined where a box, table or sentence runs over the turn."""
    out, waiting = [], []
    for pg in pages:
        blocks, notes = read_page(pg)
        last_kind = next((b.kind for b in reversed(out) if b.kind != "anchor"), None)
        for b in blocks:  # a list of related links running over the page turn
            if last_kind != "link" or b.kind != "text" or not all(c.link for c in _strip(b.paras[0][0])):
                break
            b.kind = "link"
        anchor = Block("anchor", 0, pg.no, obj=f'<a id="page-{pg.no}"></a>')
        last = next((b for b in reversed(out) if b.kind != "anchor"), None)
        first = blocks[0] if blocks else None
        merged = False
        runs_on = last and first and first.kind == last.kind == "box" and first.obj[0] == last.obj[0] and first.obj[1] \
            and last.obj[1] and continues(last.obj[1][-1], first.obj[1][0])  # head repeated in mid-sentence, p. 261
        if last and first and first.kind == "box" and (not first.obj[0] or runs_on):
            if last.kind == "box":
                a, b = last.obj[1], first.obj[1]
                if a and b and continues(a[-1], b[0]):
                    a[-1].paras[-1] += b[0].paras[0]
                    a[-1].paras += b[0].paras[1:]
                    b = b[1:]
                    flags.append((pg.no, "sentence joined over the page turn, inside a box"))
                last.obj = (last.obj[0], a + b)
                merged = True
            else:
                flags.append((pg.no, "box without a head, nothing before it to continue"))
        elif last and first and first.kind == last.kind == "table":
            pg2, i = first.obj
            before = last.obj if isinstance(last.obj, list) else [last.obj]
            if not pg2.tables[i][2] and pg2.tables[i][3] == before[-1][0].tables[before[-1][1]][3]:
                last.obj = before + [first.obj]
                merged = True
                flags.append((pg.no, "table joined over the page turn"))
        elif last and first and continues(last, first):
            last.paras[-1] += first.paras[0]
            last.paras += first.paras[1:]
            merged = True
            flags.append((pg.no, f"sentence joined over the page turn: … {last.last.text[-40:]} | {first.paras[0][0] and ''.join(c.c for c in first.paras[0][0])[:40]}"))
        if merged:
            out.insert(out.index(last), anchor)
            blocks = blocks[1:]
        # the page's footnotes come after what runs over the turn
        rest = []
        for k, b in enumerate(blocks):
            # (their marks start again on every page, so they must not slip behind the next page's)
            goes_on = b.kind in ("text", "icon", "link") and (b.x > 48 or out and out[-1].kind == "icon")
            if not notes:  # nothing to mix them up with: after the whole list
                goes_on = goes_on or b.x > 48 and b.kind not in ("box", "h1", "h2", "h3", "h4") or b.kind == "step" and b.num != "1" or b.keep
            if waiting and not goes_on:
                rest += waiting
                waiting = []
            if not merged and k == 0:
                rest.append(anchor)
                merged = True
            rest.append(b)
        if not blocks and not merged:
            rest.append(anchor)
        out += rest + waiting
        waiting = notes
    return out + waiting


def topic_body(doc, first, last, target, figure, cache):
    """Markdown body of the topic on pages first..last, and flags for the review."""
    flags = []
    pages = []
    for n in range(first, last + 1):
        cache[n] = cache.get(n) or Page(doc, n)
        pages.append(cache[n])
    if "text" not in cache:
        cache["text"] = Text(doc, target, figure)
    cache["text"].target, cache["text"].figure = target, figure
    w = Writer(cache["text"])
    return w.blocks(flow(pages, flags)), flags


# ---------------------------------------------------------------- alphabetical index

def index_body(doc, first, last, target):
    """The alphabetical index: two columns, letters as headings, sub-entries indented under theirs."""
    out, heads, text = [], [], Text([], target, None)
    for n in range(first, last + 1):
        out.append(f'<a id="page-{n}"></a>')
        if n == first:
            out.append("# Index")
        pg = Page(doc, n)
        for key in ("left", "right"):
            half = [(("page",), l) for k, l in pg.frags if (l.x0 < 206) == (key == "left")]
            whole, pg.frags = pg.frags, half
            lines = pg.lines(("page",))
            pg.frags = whole
            open_ = []
            base = min(l.x0 for l in lines)
            for ln in lines:
                if ln.text == "Index" and ln.size > 10.5:
                    continue
                if re.fullmatch(r"[A-Z]", ln.text) and not open_:
                    out.append(f"## {ln.text}")
                    heads.append(ln.text)
                    continue
                level = 0 if ln.x0 < base + 4 else 1
                open_.append((level, _strip(ln.chars), ln))
                nxt = lines[lines.index(ln) + 1] if ln is not lines[-1] else None
                done = ln.chars and any(c.link for c in ln.chars)
                if not done and nxt is not None and nxt.y - ln.y < 1.35 * ln.size and _wraps(ln, nxt):
                    continue
                md = text.md(text.join([c for _, c, _ in open_]))
                md = re.sub(r"(?<=\S)\.*(?<![,\s])(?=\[\d+\]\()", " ", md, count=1)
                if open_[0][2].bold or open_[0][0] == 0:
                    md = re.sub(r"^(.*?)(?=(?: \[\d|$))", r"**\1**", md, count=1)
                out.append("  " * open_[0][0] + "- " + md)
                open_ = []
    body = ""
    for x in out:
        item = x.lstrip().startswith("- ")
        body += ("" if not body else "\n" if item and body.rsplit("\n", 1)[-1].lstrip().startswith("- ") else "\n\n") + x
    return body


def _wraps(line, nxt):
    """An entry without a page yet runs on when the next line stands further in than a sub-entry
    would, or carries only leader dots and the number."""
    return bool(re.match(r"^[.\s]*\d", nxt.text)) or line.text.endswith("-") or nxt.text[:1].islower()
