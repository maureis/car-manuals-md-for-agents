"""Find the manual's illustrations on a page and export them as palette WebP.

A figure is a cluster of non-rectangular vector paths (intersected with the PDF clip stack,
so masked overflow does not count) and/or embedded raster pictures, snapped to the smallest
enclosing white or outlined frame that holds no body text. Small icons (legends, table
cells, inline symbols) are figures too; circled numbers and WARNING/NOTICE triangles are not.
"""

import io
import math

import pymupdf
from PIL import Image, ImageChops, ImageStat

from . import glyphs

DPI = 200
ERR_MAX = 1.5  # mean abs error (0-255) allowed when reducing the palette
LAMP = (15, 45)  # smallest height and largest width of the dark ground of a warning light icon
COLOUR_LOSS_MAX = 0.05  # share of the coloured pixels that may turn grey when reducing the palette

CHROME_TOP = 32  # running header band
CHROME_RIGHT = 395  # chapter tab band on the outer edge (right pages)
CHROME_LEFT = 25  # chapter tab band on left pages
GAP = 3  # pt: art paths closer than this belong to one figure
MIN_DIM = 8  # pt: smaller art is a boxed letter glyph (~6 pt) or a stray mark, not a figure
ICON_GROUND = (12, 60)  # pt: min and max side of a white ground drawn under a small icon
ROUND_ICON_SCORE = 200  # ringed marks reading worse than this hold an icon, not a digit (cf. glyphs)
LABEL_MAX_CHARS = 32  # text lines longer than this are body text, not labels
KEYCAP_MIN, KEYCAP_MAX = 10, 24  # pt: white square behind a small switch icon
BAR_MAX_HEIGHT, BAR_MIN_WIDTH = 4, 12  # pt: flat dark bars on a text line that make up an icon
NESTED_FRAME_MAX = 2.5  # an enclosing frame up to this many times the area belongs to the figure


def is_axis_rect_only(dr):
    """True for paths made only of rectangles or horizontal/vertical lines (boxes, rules, borders)."""
    for it in dr["items"]:
        kind = it[0]
        if kind == "re" or kind == "qu":
            continue
        if kind == "l":
            p, q = it[1], it[2]
            if abs(p.x - q.x) < 0.5 or abs(p.y - q.y) < 0.5:
                continue
        return False
    return True


def text_lines(page):
    lines = []
    for b in page.get_text("dict")["blocks"]:
        for ln in b.get("lines", []):
            t = "".join(s["text"] for s in ln["spans"]).strip()
            if t:
                lines.append((pymupdf.Rect(ln["bbox"]), t))
    return lines


def cluster(rects, gap):
    groups = []  # list of Rect
    for r in rects:
        r = pymupdf.Rect(r)
        grown = r + (-gap, -gap, gap, gap)
        merged = [g for g in groups if g.intersects(grown)]
        for g in merged:
            groups.remove(g)
            r |= g
        groups.append(r)
    # repeat until stable (merging can create new overlaps)
    changed = True
    while changed:
        changed = False
        for i, a in enumerate(groups):
            for b in groups[i + 1 :]:
                if (a + (-gap, -gap, gap, gap)).intersects(b):
                    groups.remove(b)
                    groups[i] = a | b
                    changed = True
                    break
            if changed:
                break
    return groups


def in_chrome(r, page_rect):
    return r.y1 < CHROME_TOP or r.x0 > CHROME_RIGHT or r.x1 < CHROME_LEFT


def clipped_drawings(page):
    """Drawings with their rect intersected with the active clip paths (PDF clip stack)."""
    out, stack = [], []  # stack[i] = effective clip rect for items deeper than level i
    for dr in page.get_drawings(extended=True):
        lvl = dr["level"]
        if dr["type"] == "clip":
            parent = stack[lvl - 1] if 0 < lvl <= len(stack) else page.rect
            stack = stack[:lvl] + [pymupdf.Rect(dr["scissor"]) & parent]
            continue
        if dr["type"] == "group":
            continue
        clip = stack[lvl - 1] if 0 < lvl <= len(stack) else page.rect
        r = pymupdf.Rect(dr["rect"]) & clip
        if r.is_empty and dr["rect"].width > 0 and dr["rect"].height > 0:
            continue
        dr["rect"] = r if not r.is_empty else dr["rect"]
        out.append(dr)
    return out


HEADER_WORDS = {"WARNING", "NOTICE", "CAUTION"}


def is_white(fill):
    return fill is None or min(fill) > 0.97


def is_circled_mark(page, r):
    """Small square mark that is a dark ring on light corners, e.g. a circled digit."""
    if max(r.width, r.height) > 24 or abs(r.width - r.height) > 0.2 * max(r.width, r.height):
        return False
    pix = page.get_pixmap(clip=r, matrix=pymupdf.Matrix(4, 4), colorspace=pymupdf.csGRAY)
    w, h, px = pix.width, pix.height, pix.samples
    at = lambda x, y: px[min(h - 1, max(0, int(y))) * w + min(w - 1, max(0, int(x)))]
    cx, cy, rad = w / 2, h / 2, min(w, h) / 2
    corners = [at(w * fx, h * fy) for fx in (0.06, 0.94) for fy in (0.06, 0.94)]
    if min(corners) < 200:
        return False
    # the ring sits near the edge; the anti-aliased stroke is thin, so scan a band of radii
    best = 0
    for k in range(80, 97, 2):
        ring = [at(cx + rad * k / 100 * math.cos(a / 36 * math.tau), cy + rad * k / 100 * math.sin(a / 36 * math.tau)) for a in range(36)]
        best = max(best, sum(v < 140 for v in ring) / 36)
    return best > 0.6


def is_round_icon(page, r):
    """A ringed mark whose inside matches no digit at all is a round icon (warning light,
    indicator), not a circled number: keep it as a figure."""
    digit, score = glyphs.circled_number(page, r)
    return digit is None and score > ROUND_ICON_SCORE


def _in_cell_row(f, boxes):
    """True when f is one of three or more same-height boxes laid edge to edge in a row."""
    row = [b for b in boxes if abs(b.y0 - f.y0) < 0.6 and abs(b.y1 - f.y1) < 0.6]
    run, edge = 1, f.x1
    while True:  # to the right
        nxt = next((b for b in row if abs(b.x0 - edge) < 0.6), None)
        if nxt is None:
            break
        run, edge = run + 1, nxt.x1
    edge = f.x0
    while True:  # to the left
        prv = next((b for b in row if abs(b.x1 - edge) < 0.6), None)
        if prv is None:
            break
        run, edge = run + 1, prv.x0
    return run >= 3


def detect(page, marks=None):
    """Figures on the page as [(rect, framed)] in column order.

    marks: optional list that receives the rects of circled numbers found (they are text).
    """
    pr = page.rect
    drawings = clipped_drawings(page)
    lines = text_lines(page)
    body = [r for r, t in lines if len(t) > LABEL_MAX_CHARS]

    def has_text(r):
        return any(r.intersects(lr) and (r & lr).get_area() > 0.5 * lr.get_area() for lr, _ in lines)

    art, frames, tinted, caps, outlines, grounds, bars = [], [], [], [], [], [], []
    for dr in drawings:
        r = dr["rect"] & pr
        if r.is_empty or in_chrome(r, pr):
            continue
        if is_axis_rect_only(dr):
            square = KEYCAP_MIN <= r.width <= KEYCAP_MAX and abs(r.width - r.height) < 2
            if square and dr.get("fill") and is_white(dr["fill"]):
                caps.append(r)
            elif square and dr.get("color") and max(dr["color"]) < 0.3:
                outlines.append(r)
            if is_white(dr.get("fill")):
                if r.width > 30 and r.height > 30:
                    frames.append(r)
                elif ICON_GROUND[0] <= min(r.width, r.height) and max(r.width, r.height) < ICON_GROUND[1]:
                    grounds.append(r)
            elif r.width > 30 and r.height > 30 and not has_text(r):
                tinted.append(r)
            elif max(dr["fill"]) < 0.3 and r.height <= BAR_MAX_HEIGHT and 2 < r.width < 20:
                bars.append(r)
            elif max(dr["fill"]) < 0.3 and LAMP[0] <= r.height and r.width <= LAMP[1] and r.width > r.height and not has_text(r):
                art.append(r)  # a warning light's dark ground; its symbol may be drawn only with rectangles
            continue
        art.append(r)
    # white table cells are not frames: a row of three or more boxes of one height, each
    # touching the next (an icon table with captions under the icons, p. 254)
    frames = [f for f in frames if not _in_cell_row(f, frames + tinted)]
    # a tinted box with no text inside a frame is part of that illustration
    # (outside a frame it is usually an empty table cell)
    inner = lambda r, f: f.contains(r) and f != r and f.get_area() > 1.2 * r.get_area()
    inner_tinted = [r for r in tinted if any(inner(r, f) for f in frames)]
    # a tinted box carrying callout letters is a picture drawn only with rectangles (a screen
    # of bar segments, p. 120), not a table cell
    outer = [r for r in tinted if r not in inner_tinted]
    if outer:
        letters = [b for b, _, _ in glyphs.find_boxed_letters(page)]
        inner_tinted += [r for r in outer if any((r + (-15, -2, 15, 2)).contains(b) for b in letters)]
    art += inner_tinted
    # the outline stroked around such a tinted box is not a frame either
    same = lambda a, b: max(abs(a.x0 - b.x0), abs(a.y0 - b.y0), abs(a.x1 - b.x1), abs(a.y1 - b.y1)) < 2
    frames = [f for f in frames if not any(same(f, t) for t in inner_tinted)]

    # the icon column of a "Warning light | Details/Actions" table is not a frame: an icon with
    # its caption in the cell (p. 444, "(Red)") would take the whole cell and swallow the
    # caption. Such a cell opens its row, holds text, and shares its right edge with a cell
    # that holds body text. Icon cells beside short labels keep their frame (p. 61), and so
    # do cells inside a row of illustrations (p. 260).
    fills = [dr["rect"] & pr for dr in drawings if dr.get("fill") and is_axis_rect_only(dr) and len(dr["items"]) == 1]
    text_cells = [o for o in fills if any(o.contains(b) for b in body)]
    near = lambda a, b: abs(a - b) < 0.5
    rows_with = lambda f, o: near(f.y0, o.y0) and near(f.y1, o.y1)
    frames = [
        f for f in frames
        if not (
            any(f.contains(lr) for lr, _ in lines)
            and any(rows_with(f, o) and near(f.x1, o.x0) for o in text_cells)
            and not any(rows_with(f, o) and near(o.x1, f.x0) and o.width > 2 for o in fills)
        )
    ]

    # a white key-cap square without an outline holds a switch icon (arrow, "OK", p. 515);
    # with a dark outline it is a boxed letter, read as text
    caps = [c for c in caps if not any(same(c, o) for o in outlines)]
    # a key cap's icon drawn only with rectangles (the "on" bar "|" of a switch, p. 466) is art
    for dr in drawings:
        r, fill = dr["rect"] & pr, dr.get("fill")
        if fill and max(fill) < 0.3 and is_axis_rect_only(dr) and any(c.contains(r) and c != r for c in caps):
            art.append(r)

    clusters = [g & pr for g in cluster(art, GAP)]
    # an icon drawn only as dark bars ("▬▬▬" / "▬" for the rear wiper modes, p. 228): a row of
    # flat filled rectangles on a text line, too flat for MIN_DIM; it gets the line's height
    for g in cluster(bars, GAP):
        if g.width < BAR_MIN_WIDTH or any(f.intersects(g) for f in frames):
            continue
        if any(lr.y0 <= (g.y0 + g.y1) / 2 <= lr.y1 and -30 < lr.x0 - g.x1 < 30 for lr, _ in lines):
            mid = (g.y0 + g.y1) / 2
            clusters.append(pymupdf.Rect(g.x0, mid - MIN_DIM / 2, g.x1, mid + MIN_DIM / 2))
    # embedded raster pictures; big pictures are often split into touching tiles, so
    # glue tiles first, then merge into a touching vector cluster, else stand alone
    rasters = [pymupdf.Rect(i["bbox"]) & pr for i in page.get_image_info()]
    rasters = [r for r in rasters if not r.is_empty and not in_chrome(r, pr)]
    for r in cluster(rasters, 0.5):
        if min(r.width, r.height) < 8:
            continue
        hit = [i for i, g in enumerate(clusters) if (g + (-1, -1, 1, 1)).intersects(r)]
        if hit:
            clusters[hit[0]] |= r
        else:
            clusters.append(r)

    # a picture made of small pieces (a row of bar segments, p. 112) is whole inside its frame,
    # even when no piece reaches MIN_DIM; only frames holding no body text count
    for f in frames:
        if any(f.intersects(b) and (f & b).get_area() > 0.5 * b.get_area() for b in body):
            continue
        hit = [g for g in clusters if f.contains(g) and min(g.width, g.height) < MIN_DIM]
        if len(hit) > 1:
            u = pymupdf.Rect(hit[0])
            for g in hit[1:]:
                u |= g
            clusters = [g for g in clusters if g not in hit] + [u]
    # an icon drawn on its own small white ground (a switch key cap such as "<" or "OK", a
    # framed warning light) is the whole ground, even when its art is tiny or in pieces
    for gr in grounds:
        hit = [g for g in clusters if (gr + (-1, -1, 1, 1)).contains(g)]
        if hit and not has_text(gr):
            clusters = [g for g in clusters if g not in hit] + [gr]
    figs = []
    for g in clusters:
        if min(g.width, g.height) < MIN_DIM:
            cap = next((c for c in caps if (c + (-1, -1, 1, 1)).contains(g)), None)
            if cap is None:
                continue
            g = pymupdf.Rect(cap)
        # skip circled numbers (seat positions etc.): they read as text, not pictures
        if is_circled_mark(page, g) and not is_round_icon(page, g):
            if marks is not None:
                marks.append(g)
            continue
        # skip the triangle icon of WARNING / NOTICE headings
        if max(g.width, g.height) < 20 and any(
            t.strip().upper() in HEADER_WORDS and abs(lr.y0 - g.y0) < 8 and 0 <= lr.x0 - g.x1 < 15
            for lr, t in lines
        ):
            continue
        # frame: smallest white/outlined box containing the art and no body text
        cands = [
            f
            for f in frames
            if f.contains(pymupdf.Rect(g.x0 + 2, g.y0 + 2, g.x1 - 2, g.y1 - 2))
            and not any(f.intersects(b) and (f & b).get_area() > 0.5 * b.get_area() for b in body)
        ]
        if cands:
            f = min(cands, key=lambda f: f.get_area())
            # the smallest box may be a chart's own grid inside the figure frame: take the
            # frame around it when art (axis labels drawn as paths) sits between the two (p. 508)
            ring = [
                F
                for F in cands
                if F != f and F.contains(f) and F.get_area() < NESTED_FRAME_MAX * f.get_area()
                and any(F.contains(c) and not f.intersects(c) for c in clusters)
            ]
            if ring:
                f = min(ring, key=lambda F: F.get_area())
            g = f | g  # art may poke out of an open frame
            framed = True
        else:
            framed = False
            # pull in adjacent short labels (callout letters, part names); icons get none,
            # since text beside a small icon is its legend, not part of the picture
            for r, t in lines if min(g.width, g.height) >= 40 else []:
                if len(t) <= 24 and len(t.split()) <= 4 and (g + (-4, -4, 4, 4)).intersects(r):
                    g |= r
        figs.append((g, framed))

    # merge figures that now overlap (several art clusters inside one frame)
    out = []
    for g, fr in sorted(figs, key=lambda x: -x[0].get_area()):
        if any(o.contains(g) or (o & g).get_area() > 0.3 * g.get_area() for o, _ in out):
            continue
        out.append((g, fr))
    return sorted(out, key=lambda x: (x[0].x0 > pr.width / 2, x[0].y0))


def saturation(im):
    """Per-pixel distance between the strongest and the weakest channel (0: grey)."""
    r, g, b = im.split()
    high = ImageChops.lighter(ImageChops.lighter(r, g), b)
    return ImageChops.subtract(high, ImageChops.darker(ImageChops.darker(r, g), b))


def loses_colour(full, reduced):
    """Whether a small coloured part (a pink arrow on a grey drawing) turned grey in the reduced picture."""
    before = saturation(full)
    coloured = before.point([255 if v > 48 else 0 for v in range(256)])
    after = saturation(reduced)
    # more than half of the colour is gone
    faded = ImageChops.subtract(before, ImageChops.add(after, after)).point([255 if v else 0 for v in range(256)])
    lost = ImageChops.multiply(coloured, faded).histogram()[255]
    return lost > COLOUR_LOSS_MAX * coloured.histogram()[255] + 15


def webp_bytes(im):
    """Lossless WebP with the smallest palette that keeps the picture visually intact."""
    full = im.convert("RGB")
    # the median cut splits by pixel count and may drop a small coloured part; maximum coverage keeps it
    for n, method in ((n, m) for n in (16, 32, 64) for m in (Image.Quantize.MEDIANCUT, Image.Quantize.MAXCOVERAGE)):
        q = full.quantize(n, method=method, dither=Image.Dither.NONE).convert("RGB")
        err = sum(ImageStat.Stat(ImageChops.difference(full, q)).mean) / 3
        if err <= ERR_MAX and not loses_colour(full, q):
            full, label = q, f"{n} colors"
            break
    else:
        label = "full color"
    buf = io.BytesIO()
    full.save(buf, "WEBP", lossless=True, method=6)
    return buf.getvalue(), label


def isolate(doc, pno, pad):
    """One-page copy with all content outside the crop redacted away (no stray text slivers)."""
    tmp = pymupdf.open()
    tmp.insert_pdf(doc, from_page=pno, to_page=pno)
    p = tmp[0]
    pr = p.rect
    for box in (
        pymupdf.Rect(pr.x0, pr.y0, pr.x1, pad.y0),
        pymupdf.Rect(pr.x0, pad.y1, pr.x1, pr.y1),
        pymupdf.Rect(pr.x0, pad.y0, pad.x0, pad.y1),
        pymupdf.Rect(pad.x1, pad.y0, pr.x1, pad.y1),
    ):
        if not box.is_empty:
            p.add_redact_annot(box, fill=False)
    p.apply_redactions(
        images=pymupdf.PDF_REDACT_IMAGE_REMOVE_UNLESS_INVISIBLE,
        graphics=pymupdf.PDF_REDACT_LINE_ART_REMOVE_IF_COVERED,
        text=pymupdf.PDF_REDACT_TEXT_REMOVE,
    )
    return tmp


def export_webp(doc, pno, rect, icon=False):
    """Lossless palette WebP of one figure (0-based page index), rendered from an isolated page.

    icon: cut just inside its edge, so the bracket printed beside it leaves no trace.
    Returns (bytes, palette label).
    """
    pad = rect + (-1, -1, 1, 1)
    iso = isolate(doc, pno, pad)
    px = iso[0].get_pixmap(clip=rect + (0.4, 0.4, -0.4, -0.4) if icon else pad, dpi=DPI)
    return webp_bytes(Image.frombytes("RGB", (px.width, px.height), px.samples))
