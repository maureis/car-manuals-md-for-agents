"""Read one manual page into reading-ordered items: text lines, boxes, figures and tables.

The manual is set in two columns with full-width elements (lead boxes, wide figures,
tables) cutting across them. Reading order: the page is cut into horizontal bands at
every full-width element; inside a band the left column is read before the right one.
WARNING/NOTICE boxes are read as one item holding their own lines.
"""

from dataclasses import dataclass, field

import pymupdf

from . import figures, glyphs
from .text import join_lines, normalise

PINK = (0.93, 0.0, 0.55)  # WARNING frame colour
WHITE = 0xFFFFFF


@dataclass
class Span:
    x0: float
    text: str
    font: str = ""
    size: float = 9.0
    color: int = 0
    sup: bool = False  # superscript (footnote marks)
    raw: bool = False  # already Markdown (inline image, boxed letter): no escaping


@dataclass
class Line:
    rect: pymupdf.Rect
    spans: list
    page: int
    col_top: bool = False  # first item of its column / band (paragraphs may continue here)
    room: float = 0.0  # free space up to the column's right margin
    full: bool = False  # sits on a grey heading bar that spans both columns
    ends: bool = False  # no space after the last word: the typesetting ends the line here, it does not wrap
    brk: bool = False  # in a table cell: the print starts a new line here (see _cell_breaks)

    @property
    def text(self):
        return "".join(s.text for s in self.spans).strip()

    @property
    def first(self):
        return next((s for s in self.spans if s.text.strip()), self.spans[0])


@dataclass
class Figure:
    rect: pymupdf.Rect
    page: int
    index: int  # order on the page, 1-based
    framed: bool
    name: str = ""
    inline: bool = False
    col_top: bool = False


@dataclass
class Box:
    rect: pymupdf.Rect
    page: int
    kind: str  # "WARNING" or "NOTICE"
    headed: bool  # has its own label; a box without one continues the previous box
    items: list = field(default_factory=list)
    col_top: bool = False


@dataclass
class Table:
    rect: pymupdf.Rect
    page: int
    cells: list  # [(row, col, rowspan, colspan, [Line])]
    rows: int
    cols: int
    col_top: bool = False
    header: bool = True  # the first row is a printed header row (see _has_header_row)


@dataclass
class PageInfo:
    number: int
    items: list
    figures: list
    flags: list  # [(reason, detail)] for the review page


def _is_chrome(r, page):
    return r.y1 < figures.CHROME_TOP or r.x0 > figures.CHROME_RIGHT or r.x1 < figures.CHROME_LEFT or r.y0 > page.rect.height - 20


def _boxes(page):
    """WARNING/NOTICE frames: pairs of thin vertical bars with the same colour and extent."""
    bars = []
    for dr in page.get_drawings():
        r, fill = dr["rect"], dr.get("fill")
        if fill and r.width <= 1.6 and r.height > 15 and len(dr["items"]) == 1:
            bars.append((r, tuple(round(c, 2) for c in fill)))
    boxes = []
    for i, (a, ca) in enumerate(bars):
        for b, cb in bars[i + 1 :]:
            if ca == cb and abs(a.y0 - b.y0) < 2 and abs(a.y1 - b.y1) < 2 and 100 < abs(b.x0 - a.x0) < 400:
                left, right = (a, b) if a.x0 < b.x0 else (b, a)
                # two boxes of the same height side by side (p. 181): a bar between the pair
                # belongs to a neighbouring box, so the pair is not one box
                if any(
                    c is not a and c is not b and cc == ca and left.x1 < c.x0 and c.x1 < right.x0
                    and abs(c.y0 - a.y0) < 2 and abs(c.y1 - a.y1) < 2
                    for c, cc in bars
                ):
                    continue
                if ca == PINK:
                    kind = "WARNING"
                elif all(0.6 < c < 0.85 for c in ca):  # light grey NOTICE frame
                    kind = "NOTICE"
                else:  # dark frames belong to figures
                    continue
                boxes.append((pymupdf.Rect(left.x0, left.y0, right.x1, left.y1), kind))
    return boxes


def _heading_bars(page):
    """Grey heading bars (## headings) that span both columns; table cells use a darker grey."""
    mid = page.rect.width / 2
    out = []
    for dr in page.get_drawings():
        r, fill = dr["rect"], dr.get("fill")
        if fill and 14 < r.height < 24 and all(0.83 < c < 0.87 for c in fill) and r.x0 < mid - 15 and r.x1 > mid + 15:
            out.append(r)
    return out


def _inside(inner, outer, share=0.6):
    inter = inner & outer
    return not inter.is_empty and inter.get_area() >= share * max(inner.get_area(), 0.01)


def _vertical_rules(page):
    """x of the thin near-black vertical rules drawn on the page, with their extent."""
    out = []
    for d in page.get_drawings():
        r, fill = d["rect"], d.get("fill") or d.get("color")
        if fill and max(fill) <= 0.3 and r.width < 1 and r.height > 12:
            out.append(r)
    return out


def _tables(page, figs):
    out = []
    try:
        found = page.find_tables().tables
    except Exception:  # pragma: no cover - PyMuPDF raises on odd pages
        return out
    # the outline of a framed icon in a cell (p. 449) is not a column rule
    vrules = [v for v in _vertical_rules(page) if not any(_inside(v, f[0] + (-1, -1, 1, 1), 0.9) for f in figs)]
    for t in found:
        r = pymupdf.Rect(t.bbox)
        if t.row_count < 2 or t.col_count < 2 or any(_inside(r, f[0], 0.8) for f in figs):
            continue
        cells = [pymupdf.Rect(c) for c in t.cells if c]
        xs = sorted({round(c.x0, 1) for c in cells} | {round(c.x1, 1) for c in cells})
        mine = [v for v in vrules if v.y0 < r.y1 and v.y1 > r.y0 and r.x0 - 5 < v.x0 < r.x1 + 5]
        if len(mine) >= 3 and any(not any(abs(x - (v.x0 + v.x1) / 2) < 3 for v in mine) for x in xs[1:-1]):
            continue  # column edges off the drawn rules (p. 509): leave the table to _rule_tables
        near_rules = [v for v in vrules if v.y0 < r.y1 and v.y1 > r.y0 and r.x0 - 10 < v.x0 < r.x1 + 10]
        if len(near_rules) >= 2 and r.y1 > max(v.y1 for v in near_rules) + 10:
            continue  # runs on into the text below the drawn rules (p. 451): leave it to _rule_tables
        ys = sorted({round(c.y0, 1) for c in cells} | {round(c.y1, 1) for c in cells})
        near = lambda v, grid: min(range(len(grid)), key=lambda i: abs(grid[i] - v))
        uniq = []
        for c in cells:
            if not any(abs(c.x0 - u.x0) < 0.5 and abs(c.y0 - u.y0) < 0.5 for u in uniq):
                uniq.append(c)
        grid = []
        for c in uniq:
            r0, r1 = near(c.y0, ys), near(c.y1, ys)
            c0, c1 = near(c.x0, xs), near(c.x1, xs)
            grid.append([r0, c0, max(1, r1 - r0), max(1, c1 - c0), c])
        out.append((r, grid, len(ys) - 1, len(xs) - 1))
    return out


def _split_at_cells(lines, tables):
    """Cut a text line whose spans run across a cell edge into one line per cell: the PDF may
    join the words of neighbouring header cells into one line ("Lane display" + "Steering
    icon", p. 254)."""
    out = []
    for ln in lines:
        cuts = sorted(
            {round(g[4].x0, 1) for r, grid, _, _ in tables if _inside(ln.rect, r, 0.5) for g in grid
             if g[4].y0 - 1 <= ln.rect.y0 and ln.rect.y1 <= g[4].y1 + 1 and ln.rect.x0 + 1 < g[4].x0 < ln.rect.x1 - 1}
        )
        if not cuts:
            out.append(ln)
            continue
        pieces = [[]]
        for sp in sorted(ln.spans, key=lambda s: s.x0):
            if pieces[-1] and any(pieces[-1][-1].x0 < c <= sp.x0 for c in cuts):
                pieces.append([])
            pieces[-1].append(sp)
        if len(pieces) == 1:
            out.append(ln)
            continue
        for k, part in enumerate(pieces):
            part = [sp for sp in part if sp.text.strip()] or part
            x1 = pieces[k + 1][0].x0 if k + 1 < len(pieces) else ln.rect.x1
            piece = Line(pymupdf.Rect(part[0].x0, ln.rect.y0, x1, ln.rect.y1), part, ln.page)
            piece.full = ln.full
            out.append(piece)
    return out


def _rows_then_x(items):
    """Sort lines and icons of a cell into printed rows (items overlapping vertically), each left to right."""
    rows = []
    for it in sorted(items, key=lambda ln: ln.rect.y0):
        row = rows[-1] if rows else None
        if row and min(r.rect.y1 for r in row) - it.rect.y0 > 0.4 * it.rect.height:
            row.append(it)
        else:
            rows.append([it])
    return [it for row in rows for it in sorted(row, key=lambda ln: ln.rect.x0)]


CELL_PAD = 3  # pt between a cell's rule and its text
CELL_BREAK_START = tuple("•▶●(")  # a cell line opening an entry ("▶2ZR-FXE engine", "(Reference)")


def _cell_breaks(items, crect):
    """Mark the printed line breaks inside one table cell (Line.brk on a row's first item).

    A row starts a new line when it opens an entry (bullet, ▶ marker, bracket, capital, digit) or the
    previous row ends a sentence, and its first word would have fitted on the previous row; an
    icon is always on a line of its own. A word broken with a hyphen never breaks.
    """
    rows = []
    for it in items:  # items come in printed rows, each left to right (_rows_then_x)
        if rows and min(r.rect.y1 for r in rows[-1]) - it.rect.y0 > 0.4 * it.rect.height:
            rows[-1].append(it)
        else:
            rows.append([it])
    icon = lambda row: all(s.raw and s.text.startswith("{{fig:") for ln in row for s in ln.spans if s.text.strip())
    text = lambda row: " ".join(ln.text for ln in row).strip()
    for prev, row in zip(rows, rows[1:]):
        before, after = text(prev), text(row)
        if not before or not after or (before.endswith("-") and not before.endswith(" -")):
            continue
        if icon(prev) or icon(row) or after.startswith(CELL_BREAK_START[:3]):
            row[0].brk = True
            continue
        if not (before.endswith((".", ":", "!", "?")) or after[:1].isupper() or after[:1].isdigit() or after.startswith("(")):
            continue
        used = max(ln.rect.x1 for ln in prev) - min(ln.rect.x0 for ln in prev)
        free = crect.width - 2 * CELL_PAD - used
        first = row[0]
        word = first.text.split()[0]
        if free > first.rect.width * len(word) / max(len(first.text), 1) + 4:
            row[0].brk = True


def _rule_tables(page, known, figs=()):
    """Tables drawn with thin rules that find_tables misses (cells holding illustrations or icons).

    Returns the same shape as _tables: (rect, [[row, col, rowspan, colspan, cell rect]], rows, cols).
    """
    H, V = [], []
    for d in page.get_drawings():
        r = d["rect"]
        fill = d.get("fill") or d.get("color")
        if not fill or max(fill) > 0.3:  # table rules are near-black
            continue
        if r.height < 1 and r.width > 25:
            H.append(r)
        elif r.width < 1 and r.height > 12:
            V.append(r)
    out = []
    used = set()
    for i, h in enumerate(H):
        if i in used:
            continue
        # grow a group of rules that touch each other
        group_h, group_v, box = {i}, set(), pymupdf.Rect(h)
        changed = True
        while changed:
            changed = False
            for j, v in enumerate(V):
                if j not in group_v and (v + (-1.5, -1.5, 1.5, 1.5)).intersects(box) and any(
                    (v + (-1.5, -1.5, 1.5, 1.5)).intersects(H[k]) for k in group_h
                ):
                    group_v.add(j); box |= v; changed = True
            for k, h2 in enumerate(H):
                if k not in group_h and any((h2 + (-1.5, -1.5, 1.5, 1.5)).intersects(V[j]) for j in group_v):
                    group_h.add(k); box |= h2; changed = True
        used |= group_h
        if len(group_h) < 3 or len(group_v) < 3 or any(_inside(box, k, 0.6) or _inside(k, box, 0.6) for k in known):
            continue
        if any(_inside(box, f, 0.8) for f in figs):  # the rules belong to an illustration
            continue
        if figs and all(any(_inside(V[j], f + (-2, -2, 2, 2), 0.9) for f in figs) for j in group_v):
            # every vertical rule is a figure's frame edge: two framed photos side by side,
            # joined by a callout line across the gutter (p. 491), are not a table
            continue
        hs = [H[k] for k in group_h]
        vs = [V[j] for j in group_v]
        merge = lambda vals: [v for n, v in enumerate(sorted(vals)) if n == 0 or v - sorted(vals)[n - 1] > 2]
        ys = merge([(r.y0 + r.y1) / 2 for r in hs])
        xs = merge([(r.x0 + r.x1) / 2 for r in vs])
        if len(xs) < 3 or len(ys) < 3:
            continue
        nr, nc = len(ys) - 1, len(xs) - 1

        def v_rule(x, y0, y1):  # a vertical rule at x covering the band y0..y1
            return any(abs((r.x0 + r.x1) / 2 - x) < 2 and r.y0 <= y0 + 2 and r.y1 >= y1 - 2 for r in vs)

        def h_rule(y, x0, x1):
            return any(abs((r.y0 + r.y1) / 2 - y) < 2 and r.x0 <= x0 + 2 and r.x1 >= x1 - 2 for r in hs)

        parent = {(a, b): (a, b) for a in range(nr) for b in range(nc)}

        def find(u):
            while parent[u] != u:
                u = parent[u]
            return u

        for a in range(nr):
            for b in range(nc):
                if b + 1 < nc and not v_rule(xs[b + 1], ys[a], ys[a + 1]):
                    parent[find((a, b + 1))] = find((a, b))
                if a + 1 < nr and not h_rule(ys[a + 1], xs[b], xs[b + 1]):
                    parent[find((a + 1, b))] = find((a, b))
        groups = {}
        for u in parent:
            groups.setdefault(find(u), []).append(u)
        grid = []
        for units in groups.values():
            r0 = min(u[0] for u in units); r1 = max(u[0] for u in units) + 1
            c0 = min(u[1] for u in units); c1 = max(u[1] for u in units) + 1
            grid.append([r0, c0, r1 - r0, c1 - c0, pymupdf.Rect(xs[c0], ys[r0], xs[c1], ys[r1])])
        if len(grid) >= 4:  # a framed figure or a box has no inner cells
            out.append((pymupdf.Rect(xs[0], ys[0], xs[-1], ys[-1]), grid, nr, nc))
    return out


def _shaded(page):
    """Grey cell shading: light, non-white fills."""
    out = []
    for d in page.get_drawings():
        f = d.get("fill")
        if f and 0.6 < min(f) and max(f) < 0.97:
            out.append(d["rect"])
    return out


def _has_header_row(cells, shading):
    """Whether the table's first row is a printed header row.

    A header row is shaded across its column cells (empty cells aside): "Function | Default
    setting | ..." (p. 516), "Fixture | Description" (p. 62), " | 2ZR-FXE | M20A-FXS" (p. 507).
    A label/value table shades only its label column (p. 510 "Make | ▶ 2ZR-FXE engine ..."),
    and a table without shading (p. 61) has no header either.
    """
    def shaded(lines):
        if not lines:
            return None
        r = pymupdf.Rect(lines[0].rect)
        for ln in lines:
            r |= ln.rect
        return any((f & r).get_area() > 0.8 * r.get_area() for f in shading)

    first = {col: shaded(lines) for row, col, rs, cs, lines in cells if row == 0}
    marks = [v for v in first.values() if v is not None]
    return bool(marks) and all(marks) and any(first.get(c) for c in first if c > 0)


PIECE_GAP = 6  # pt: pieces of one printed line this close join across the page middle


def _baseline_groups(spans):
    """Split one PDF text line where its spans leave the baseline: PyMuPDF may join the texts of
    two table cells that sit at different heights into one line (p. 478, "Rear left-hand side" /
    "In front of the front"). Superscripts (small type) stay with their line."""
    groups, last = [], None
    for s in spans:
        b = pymupdf.Rect(s["bbox"])
        text = s["text"].strip() and s["size"] >= 8 and not s["font"].startswith(("Symbol", "Wingdings", "ZapfDingbats"))
        if text and last is not None:
            ov = min(b.y1, last.y1) - max(b.y0, last.y0)
            if ov < 0.5 * min(b.height, last.height):
                groups.append([])
        if not groups:
            groups.append([])
        groups[-1].append(s)
        if text:
            last = b
    return groups


def read_page(doc, pno):
    """Items of one page (1-based number) in reading order, plus its figures and review flags."""
    page = doc[pno - 1]
    flags = []
    marks = []
    figs = figures.detect(page, marks)
    fig_objs = [Figure(r, pno, i, fr) for i, (r, fr) in enumerate(figs, 1)]
    for f in fig_objs:
        if not f.framed and max(f.rect.width, f.rect.height) >= 40:
            flags.append(("unframed figure", f"figure {f.index}: crop may be loose or clipped"))

    big = [f for f in fig_objs if max(f.rect.width, f.rect.height) >= 40]
    small = [f for f in fig_objs if max(f.rect.width, f.rect.height) < 40]

    # glyph marks drawn as shapes, read into text
    tokens = []  # (rect, Span) placed into lines later
    for r, letter, score in glyphs.find_boxed_letters(page):
        if any(_inside(r, f.rect) for f in big):
            continue
        tokens.append((r, Span(r.x0, f"`{letter}`", raw=True)))
        if score > glyphs.DOUBTFUL * glyphs.MAX_SCORE:
            flags.append(("doubtful letter", f"read `{letter}` at ({r.x0:.0f},{r.y0:.0f}), score {score:.0f}"))
    for r in marks:
        if any(_inside(r, f.rect) for f in big):
            continue
        ch, score = glyphs.circled_number(page, r)
        if ch is None:
            flags.append(("unreadable circled mark", f"at ({r.x0:.0f},{r.y0:.0f}), score {score:.0f}"))
            ch = "◯"
        elif score > glyphs.DOUBTFUL * glyphs.MAX_SCORE_CIRCLED:
            flags.append(("doubtful circled number", f"read {ch} at ({r.x0:.0f},{r.y0:.0f}), score {score:.0f}"))
        tokens.append((r, Span(r.x0, ch)))

    tables = _tables(page, figs)
    tables += _rule_tables(page, [t[0] for t in tables], [f[0] for f in figs])
    boxes = _boxes(page)

    # text lines
    lines = []
    for b in page.get_text("dict")["blocks"]:
        for ln in b.get("lines", []):
            if abs(ln["dir"][1]) > 0.1:
                continue
            for raw in _baseline_groups(ln["spans"]):
                r = pymupdf.Rect(raw[0]["bbox"])
                for s in raw[1:]:
                    r |= s["bbox"]
                if _is_chrome(r, page) or any(_inside(r, f.rect) for f in big):
                    continue
                spans = []
                for s in raw:
                    if not s["text"] or s["size"] < 4:  # invisible running-header copies
                        continue
                    spans.append(
                        Span(s["bbox"][0], normalise(s["text"], s["font"]), s["font"], s["size"], s["color"], bool(s["flags"] & 1) or s["size"] < 8)
                    )
                if spans and "".join(x.text for x in spans).strip():
                    # line box from the text spans only: a 12 pt arrow glyph would stretch it
                    body = [
                        pymupdf.Rect(s["bbox"])
                        for s in raw
                        if s["text"].strip() and s["size"] >= 4 and not s["font"].startswith(("Symbol", "Wingdings", "ZapfDingbats"))
                    ]
                    if body:
                        r = body[0]
                        for br in body[1:]:
                            r |= br
                    last = next(s["text"] for s in reversed(raw) if s["text"])
                    lines.append(Line(r, spans, pno, ends=not last[-1].isspace()))

    # a heading on a grey bar across both columns cuts the page like any full-width item
    # (its text alone is short, e.g. "Engine", p. 506)
    for bar in _heading_bars(page):
        for ln in lines:
            if _inside(ln.rect, bar, 0.8):
                ln.full = True

    cell_rects = [g[4] for t in tables for g in t[1]]

    def _other_cell(a, b):
        """True when a and b sit in different cells of a table."""
        ca = next((c for c in cell_rects if _inside(a, c, 0.5)), None)
        cb = next((c for c in cell_rects if _inside(b, c, 0.5)), None)
        return ca is not cb

    # small figures and glyph tokens sit inside a text line when they share its baseline band
    def attach(rect, span):
        for ln in lines:
            ov = min(ln.rect.y1, rect.y1) - max(ln.rect.y0, rect.y0)
            same_col = (rect.x0 < page.rect.width / 2) == (ln.rect.x0 < page.rect.width / 2) or (
                ln.rect.x0 < rect.x0 < ln.rect.x1
            )
            near = rect.x0 < ln.rect.x1 + 15 and rect.x1 > ln.rect.x0 - 15
            if near and _other_cell(rect, ln.rect):
                continue
            if ov > 0.4 * min(ln.rect.height, rect.height) and same_col and near:
                ln.spans.append(span)
                ln.spans.sort(key=lambda s: s.x0)
                ln.rect |= rect
                return True
        return False

    # an icon column inside a table is the table's, not an icon legend (p. 265)
    legend_icons = [
        f for f in fig_objs
        if f.rect.height < 40 and f.rect.width < 70 and not any(_inside(f.rect, t[0], 0.8) for t in tables)
    ]
    lines = _icon_legends(lines, legend_icons, pno)

    for rect, span in tokens:
        if not attach(rect, span):
            lines.append(Line(pymupdf.Rect(rect), [span], pno))
    for f in small:
        if f.inline or any(_inside(f.rect, t[0], 0.8) for t in tables):
            continue
        f.inline = attach(f.rect, Span(f.rect.x0, f"{{{{fig:{pno}:{f.index}}}}}", raw=True))

    # tables take their lines and icons
    lines = _split_at_cells(lines, tables)
    table_objs = []
    shading = _shaded(page) if tables else []
    for r, grid, nrows, ncols in tables:
        cells = []
        for row, col, rs, cs, crect in grid:
            mine = [ln for ln in lines if _inside(ln.rect, crect, 0.5)]
            for f in fig_objs:
                if _inside(f.rect, crect, 0.8):
                    mine.append(Line(f.rect, [Span(f.rect.x0, f"{{{{fig:{pno}:{f.index}}}}}", raw=True)], pno))
                    f.inline = True
            mine = _rows_then_x(mine)
            _cell_breaks(mine, crect)
            cells.append((row, col, rs, cs, mine))
        lines = [ln for ln in lines if not _inside(ln.rect, r, 0.5)]
        table_objs.append(Table(r, pno, cells, nrows, ncols, header=_has_header_row(cells, shading)))
        flags.append(("table", f"{nrows}x{ncols} table at y={r.y0:.0f}: check structure and merged cells"))

    # pieces of one printed line (split around a gap or a glyph) become one line
    merged = []
    for ln in sorted(lines, key=lambda ln: ln.rect.x0):
        host = next(
            (
                m
                for m in merged
                if min(m.rect.y1, ln.rect.y1) - max(m.rect.y0, ln.rect.y0) > 0.5 * min(m.rect.height, ln.rect.height)
                and (
                    0 <= ln.rect.x0 - m.rect.x1 < 25
                    # overlapping on the same baseline: an icon attached to a piece widened it (p. 115)
                    or (ln.rect.x0 < m.rect.x1 and abs((m.rect.y0 + m.rect.y1) - (ln.rect.y0 + ln.rect.y1)) < 4)
                )
                and (
                    (m.rect.x0 < page.rect.width / 2 - 10) == (ln.rect.x0 < page.rect.width / 2 - 10)
                    # a full-width line split by a boxed letter crosses the middle (p. 491); the
                    # column gutter is wider than this
                    or 0 <= ln.rect.x0 - m.rect.x1 < PIECE_GAP
                )
            ),
            None,
        )
        if host is not None:
            host.spans = sorted(host.spans + ln.spans, key=lambda s: s.x0)
            host.rect |= ln.rect
        else:
            merged.append(ln)
    lines = merged

    # boxes take their lines and figures
    box_objs = []
    for r, kind in boxes:
        mine = [ln for ln in lines if _inside(ln.rect, r, 0.6)]
        lines = [ln for ln in lines if ln not in mine]
        label = [ln for ln in mine if ln.text.upper() in figures.HEADER_WORDS]
        headed = bool(label)
        mine = [ln for ln in mine if ln not in label]
        figs_in = [f for f in fig_objs if not f.inline and _inside(f.rect, r, 0.6)]
        for f in figs_in:
            f.inline = True  # placed by the box
        items = sorted(mine + figs_in, key=lambda it: (round(it.rect.y0), it.rect.x0))
        box_objs.append(Box(r, pno, kind, headed, items))

    _mark_short([ln for ln in lines], page.rect.width / 2)
    for b in box_objs:
        _mark_short([it for it in b.items if isinstance(it, Line)], page.rect.width / 2)

    free_figs = [f for f in fig_objs if not f.inline and not any(_inside(f.rect, t.rect, 0.8) for t in table_objs)]
    items = lines + box_objs + free_figs + table_objs
    ordered = _order(items, page.rect.width)
    return PageInfo(pno, ordered, fig_objs, flags)


LEGEND_MIN_ICONS = 3  # icons stacked in one column before it is read as an icon legend
LEGEND_TEXT_GAP = 15  # pt: the entry text starts at most this far right of its icon


def _icon_legends(lines, candidates, pno):
    """Icon legends set as a column of icons with the entry text beside each icon and a caption
    ("(Red)", "(Flashes)") under some icons (warning light lists, pp. 97-99).

    The text of an entry may start above its icon (centred on a tall icon), so the icon is put at
    the start of the entry's first text line, followed by its caption; the other lines stay as
    they are and join the entry as usual. A text line belongs to the icon it overlaps most, else
    to the icon above it; a caption (a short line under the icon, left of the text) to the icon
    above it. Returns the lines without the captions.
    """
    cy = lambda r: (r.y0 + r.y1) / 2
    ov = lambda a, b: min(a.y1, b.y1) - max(a.y0, b.y0)

    def beside(f):
        # an entry text has a word: an icon with only a full stop beside it ends a sentence
        # ("... and then press" / "[OK].", p. 414), even when such icons stack in one column
        return [
            ln for ln in lines
            if -2 <= ln.rect.x0 - f.rect.x1 < LEGEND_TEXT_GAP and abs(cy(ln.rect) - cy(f.rect)) < f.rect.height
            and any(c.isalnum() for c in ln.text)
        ]

    def opens_row(f):  # no text just before the icon on its row: not an icon inside a sentence
        return not any(
            -20 < f.rect.x0 - ln.rect.x1 < 20 and ln.rect.x0 < f.rect.x0 and ov(ln.rect, f.rect) > 0.3 * ln.rect.height
            for ln in lines
        )

    icons = [f for f in candidates if not f.inline and beside(f) and opens_row(f)]
    columns = []
    for f in sorted(icons, key=lambda f: f.rect.y0):
        col = next((c for c in columns if abs(c[0].rect.x0 - f.rect.x0) < 3), None)
        if col is None:
            columns.append([f])
        else:
            col.append(f)
    captions = set()
    for col in columns:
        if len(col) < LEGEND_MIN_ICONS:
            continue
        text_x = min(ln.rect.x0 for f in col for ln in beside(f))
        top, bottom = col[0].rect.y0 - 20, col[-1].rect.y1 + 20
        mine = {id(f): ([], []) for f in col}  # icon -> (caption lines, text lines)
        for ln in lines:
            if not top <= cy(ln.rect) <= bottom:
                continue
            if abs(ln.rect.x0 - text_x) < 3 or any(ln in beside(f) for f in col):
                best = max(col, key=lambda f: ov(f.rect, ln.rect))
                if ov(best.rect, ln.rect) <= 0:
                    above = [f for f in col if f.rect.y1 <= ln.rect.y0]
                    best = above[-1] if above else col[0]
                mine[id(best)][1].append(ln)
            elif ln.rect.x0 >= col[0].rect.x0 - 10 and ln.rect.x1 <= text_x + 1:
                above = [f for f in col if f.rect.y1 <= ln.rect.y0 + 3]
                if above:
                    mine[id(above[-1])][0].append(ln)
        for f in col:
            caption, text = (sorted(x, key=lambda ln: ln.rect.y0) for x in mine[id(f)])
            if not text:
                continue
            first = text[0]
            lead = [Span(f.rect.x0, f"{{{{fig:{pno}:{f.index}}}}}", raw=True)]
            if caption:
                # the narrow caption breaks words without a hyphen ("(Green/W" + "hite)", p. 98);
                # the PDF text then lacks the trailing space a line ending at a word end has
                parts = [caption[0].text]
                for a, b in zip(caption, caption[1:]):
                    raw = "".join(sp.text for sp in a.spans)
                    if not raw.endswith(" ") and not raw.endswith("-") and b.text[:1].islower():
                        parts[-1] += b.text
                    else:
                        parts.append(b.text)
                lead += [Span(f.rect.x0, join_lines(parts), caption[0].first.font, caption[0].first.size), Span(f.rect.x0, " ")]
                captions.update(id(ln) for ln in caption)
            # keep them ahead of the text when spans are sorted; the icon keeps its own x, so
            # a wrapped line under the icon is read as the entry's continuation (p. 204)
            base = min(f.rect.x0, first.rect.x0 - len(lead))
            for k, sp in enumerate(lead):
                sp.x0 = base + k * 0.01
            first.spans = lead + first.spans
            f.inline = True
    return [ln for ln in lines if id(ln) not in captions]


def _mark_short(lines, mid):
    """Record each line's free space up to its column's right margin."""
    for left in (True, False):
        col = [ln for ln in lines if (ln.rect.x0 < mid - 10) == left]
        if not col:
            continue
        right = max(ln.rect.x1 for ln in col)
        for ln in col:
            ln.room = right - ln.rect.x1


def _order(items, width):
    """Bands cut at full-width items; left column before right inside each band.

    col_top marks where the reading flow jumps (page start, top of a right column), the
    only places a paragraph may run on from somewhere else.
    """
    mid = width / 2
    full = lambda it: getattr(it, "full", False) or (it.rect.x0 < mid - 15 and it.rect.x1 > mid + 15)
    cuts = sorted((it for it in items if full(it)), key=lambda it: it.rect.y0)
    rest = [it for it in items if not full(it)]
    out = []
    top = -1.0
    for cut in cuts + [None]:
        bottom = cut.rect.y0 if cut else 1e9
        band = [it for it in rest if top <= it.rect.y0 < bottom]
        for left in (True, False):
            col = sorted((it for it in band if (it.rect.x0 < mid - 10) == left), key=lambda it: (round(it.rect.y0, 1), it.rect.x0))
            if col and (not left or not out):
                col[0].col_top = True
            out += col
        if cut:
            cut.col_top = not out
            out.append(cut)
            top = cut.rect.y0 + 0.01
    leftover = [it for it in rest if it not in out]
    return out + leftover
