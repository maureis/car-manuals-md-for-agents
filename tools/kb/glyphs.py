"""Read characters the manual draws as shapes instead of text.

Boxed callout letters (`A`, `B` ...) and circled seat numbers (①-④) are vector or raster
marks with no text layer. They are read by template matching: the mark is rendered,
binarised, cropped to its ink and compared with letters rendered in a bold sans font.
"""

import string
from functools import lru_cache

import pymupdf
from PIL import Image, ImageChops

N = 24  # normalised glyph size in pixels
MAX_SCORE = 80  # best-match distance above this is treated as unreadable (boxed letters)
MAX_SCORE_CIRCLED = 140  # circled digits match less tightly (thin strokes, ring remnants)
DOUBTFUL = 0.75  # a read scoring above this share of its limit is flagged for review
CIRCLED = dict(zip("123456789", "①②③④⑤⑥⑦⑧⑨"))


def _norm(pix):
    im = Image.frombytes("L", (pix.width, pix.height), pix.samples).point(lambda v: 0 if v < 128 else 255)
    bb = ImageChops.invert(im).getbbox()
    return im.crop(bb).resize((N, N)) if bb else None


@lru_cache(maxsize=None)
def _templates(chars, font):
    out = {}
    for ch in chars:
        doc = pymupdf.open()
        p = doc.new_page(width=60, height=60)
        p.insert_text((10, 45), ch, fontname=font, fontsize=40)
        out[ch] = _norm(p.get_pixmap(dpi=144, colorspace=pymupdf.csGRAY))
    return out


def _distance(a, b):
    return sum(abs(x - y) for x, y in zip(a.tobytes(), b.tobytes())) / 255


def _match(page, rect, chars, font, limit):
    g = _norm(page.get_pixmap(clip=rect, dpi=600, colorspace=pymupdf.csGRAY))
    if g is None:
        return None, 1e9
    score, ch = min((_distance(g, t), c) for c, t in _templates(chars, font).items())
    return (ch if score <= limit else None), score


def boxed_letter(page, box):
    """Letter inside a small outlined square, or None. Returns (letter, score)."""
    # callout letters are bold
    return _match(page, box + (1.2, 1.2, -1.2, -1.2), string.ascii_uppercase, "hebo", MAX_SCORE)


def circled_number(page, rect):
    """Digit inside a circled mark as ①..⑨, or None. Returns (char, score)."""
    w, h = rect.width, rect.height
    # the digit sits inside the ring; crop the ring away. Circled digits are a regular weight
    inner = pymupdf.Rect(rect.x0 + 0.3 * w, rect.y0 + 0.25 * h, rect.x1 - 0.3 * w, rect.y1 - 0.25 * h)
    digit, score = _match(page, inner, "123456789", "helv", MAX_SCORE_CIRCLED)
    return (CIRCLED.get(digit) if digit else None), score


def find_boxed_letters(page):
    """Small outlined squares holding a drawn letter: [(rect, letter, score)]."""
    found = []
    for dr in page.get_drawings():
        r = dr["rect"]
        if (
            dr["type"] in ("s", "fs")
            and len(dr["items"]) == 1
            and dr["items"][0][0] == "re"
            and 8 < r.width < 14
            and 8 < r.height < 14
            and not any(r == f[0] for f in found)
        ):
            letter, score = boxed_letter(page, r)
            if letter:
                found.append((r, letter, score))
    return found
