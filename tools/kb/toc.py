"""Parse the manual's printed table of contents into parts, sections and topics."""

import re

import pymupdf

from .text import join_lines, slugify

ENTRY = re.compile(r"^(?P<title>.*?)\s*\.{2,}\s*(?P<page>\d+)$")
SECTION = re.compile(r"^(?P<num>\d-\d)\.\s*(?P<title>.+)$")
PART = re.compile(r"^(?P<num>\d)\s*(?P<title>\D.*)$")


def _lines(page):
    """TOC lines in reading order (left column, then right), with their style."""
    mid = page.rect.width / 2
    rows = []
    for b in page.get_text("dict")["blocks"]:
        for ln in b.get("lines", []):
            spans = [s for s in ln["spans"] if s["text"].strip()]
            if not spans:
                continue
            r = pymupdf.Rect(ln["bbox"])
            if r.y1 < 30:  # running header
                continue
            text = "".join(s["text"] for s in spans).strip()
            bold = all("Bold" in s["font"] for s in spans)
            size = max(s["size"] for s in spans)
            rows.append((r.x0 > mid - 20, r.y0, r.x0, text, bold, size))
    # x as indent from the column's left margin, so both columns compare alike
    margin = {col: min(r[2] for r in rows if r[0] == col) for col in {r[0] for r in rows}}
    rows = [(c, y, x - margin[c], t, b, sz) for c, y, x, t, b, sz in rows]
    rows.sort()
    return rows


def parse_toc(doc, pages):
    """Return {"front": [...], "parts": [{num, title, sections: [{num, title, topics}]}], "back": [...]}.

    pages: 1-based page numbers of the printed table of contents.
    """
    front, back, parts = [], [], []
    section = None
    pending = []  # wrapped entry lines waiting for their page number
    label = None  # part whose label is being read (a label precedes its sections)
    in_back = False  # after the "Index" label: back-matter entries

    def part(num):
        found = next((p for p in parts if p["num"] == num), None)
        if found is None:
            found = {"num": num, "title": "", "sections": []}
            parts.append(found)
        return found

    for pno in pages:
        for _, _, x, text, bold, size in _lines(doc[pno - 1]):
            if bold and size > 10.5:  # part label, e.g. "1 For safety and security"
                m = PART.match(text)
                if m:
                    label = part(int(m["num"]))
                    label["title"] = m["title"]
                elif text == "Index":
                    label, section, in_back = None, None, True
                elif label is not None:  # wrapped label ("and indicators")
                    label["title"] += " " + text
                continue
            label = None
            if text.isdigit():  # chapter tab numbers
                continue
            if bold:
                m = SECTION.match(text)
                if m:
                    section = {"num": m["num"], "title": m["title"], "topics": []}
                    part(int(m["num"][0]))["sections"].append(section)
                elif section is not None and not section["topics"]:
                    section["title"] = join_lines([section["title"], text])
                continue
            pending.append((x, text))
            m = ENTRY.match(join_lines([t for _, t in pending]))
            if m:
                entry = {"title": m["title"].strip(), "slug": slugify(m["title"]), "page": int(m["page"])}
                indented = pending[0][0] > 10  # topics sit indented under their section
                if indented and section is not None and not in_back:
                    section["topics"].append(entry)
                else:
                    (back if in_back else front).append(entry)
                pending = []
    for p in parts:
        p["title"] = re.sub(r"\s+", " ", p["title"]).strip()
        p["slug"] = f'{p["num"]}-{slugify(p["title"])}'
        for s in p["sections"]:
            s["slug"] = f'{s["num"]}-{slugify(s["title"])}'
    parts.sort(key=lambda p: p["num"])
    return {"front": front, "parts": parts, "back": back}


def parse_outline(doc):
    """The same structure as parse_toc from the PDF's bookmarks: parts "1 …", sections "1-1. …",
    topics below them; other top entries are front matter (their children) or the index."""
    front, back, parts = [], [], []
    clean = lambda t: re.sub(r"\s+", " ", t).strip()
    entry = lambda t, page: {"title": t, "slug": slugify(t), "page": page}
    top = section = None
    for level, title, page, *_ in doc.get_toc():
        title = clean(title)
        if level == 1:
            m = re.match(r"(\d+) (.+)$", title)
            section = None
            top = {"num": int(m[1]), "title": m[2], "sections": [], "slug": f"{m[1]}-{slugify(m[2])}"} if m else title
            if m:
                parts.append(top)
            elif title == "Index":
                back.append(entry("Index", page))
        elif level == 2 and isinstance(top, dict):
            num, _, name = title.partition(". ")
            section = {"num": num, "title": name, "topics": [], "slug": f"{num}-{slugify(name)}"}
            top["sections"].append(section)
        elif level == 2:
            front.append(entry(title, page))
        elif level == 3 and section is not None:
            section["topics"].append(entry(title, page))
    return {"front": front, "parts": parts, "back": back}
