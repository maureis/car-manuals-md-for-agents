"""Render reading-ordered page items into topic Markdown (see docs/conventions.md)."""

import os
import re
from dataclasses import dataclass, field

from .layout import Box, Figure, Line, Table
from .text import join_lines, slugify

WHITE = 0xFFFFFF
STEP_GREY = 0x808284
TERMINAL = tuple('.:!?')  # a closing bracket does not end a sentence ("(clips)")
FIG_TOKEN = re.compile(r"\{\{fig:(\d+):(\d+)\}\}")
XREF = re.compile(r"(\()?→P\.\s?(\d+)((?:,\s?\d+)*)(\))?")
SUPERSCRIPT = str.maketrans("0123456789", "⁰¹²³⁴⁵⁶⁷⁸⁹")
BARE_XREF = re.compile(r"(?<![→\w\[])P\.(\d+)((?:,\s?\d+)*)")  # "refer to P.50", "Points to remember: P.49"


# ---------------------------------------------------------------- line classification

def classify(line: Line) -> str:
    """Kind of a text line: h1, h2, lead, h3, bullet, subbullet, step, legend, marker, footnote, text."""
    f = line.first
    t = f.text.strip()
    if f.font.startswith("ArialBlack") and f.color == WHITE:
        return "h1"
    if t.startswith("■"):
        return "h3"
    if t.startswith("●"):
        return "bullet"
    if t.startswith("•"):
        return "subbullet"
    if t.startswith("▶"):
        return "marker"
    if f.font.startswith("ArialBlack") and f.color != WHITE and t.isdigit():
        return "step"
    if f.raw and (f.text.startswith("`") or f.text.startswith("{{fig:")):
        return "legend"  # boxed letter or icon opening a legend entry
    if t.startswith("*") and f.sup:
        return "footnote"
    # a Symbol-font arrow in "(→P.176)" has no bold cut and does not end a bold line
    bold = all("Bold" in s.font or s.raw or not s.text.strip() or s.font.startswith("Symbol") for s in line.spans)
    if bold and f.size >= 10.5:
        return "h2"
    if bold and f.size >= 9.8:
        return "lead"
    if bold:
        return "boldtext"
    return "text"


def escape(text: str) -> str:
    text = text.replace("\\", "\\\\").replace("*", "\\*").replace("_", "\\_")
    text = text.replace("<", "&lt;").replace(">", "&gt;")
    return text


def line_markdown(line: Line, strip_marker=True) -> str:
    out = []
    for i, s in enumerate(line.spans):
        t = s.text
        if i == 0 or (strip_marker and not "".join(x.text for x in line.spans[:i]).strip()):
            if strip_marker:
                t = t.lstrip()
                t = re.sub(r"^[■●•▶]\s*", "", t)
        if s.raw:
            out.append(f" {t} ")
        elif s.sup and t.strip().isdigit() and re.search(r"[A-Za-z]$", "".join(out)):
            out.append(t.strip().translate(SUPERSCRIPT))  # unit exponent: "cm³", "kgf/cm²"
        else:
            out.append(escape(t))
    md = re.sub(r"[ \t]+", " ", "".join(out)).strip()
    md = re.sub(r"\( (?=`|!\[)", "(", md)  # no space after an opening bracket before one either ("(A)", p. 419)
    return re.sub(r" ([.,;:)])", r"\1", md)  # no space before punctuation after an inline image or letter


def _ends_sentence(md):
    return md.endswith(TERMINAL) or bool(re.search(r"\(→P\.[^)]*\)$", md)) or md.endswith(".)")


def _hard_break(prev, line):
    """prev ends a sentence and the next line's first word would have fitted after it."""
    if prev is None or prev.page != line.page:
        return False
    if not (_ends_sentence(line_markdown(prev)) or line_markdown(line)[:1].isupper()):
        return False
    if line.text.startswith("Failure to do so") and _ends_sentence(line_markdown(prev)):
        # the print sets the consequence on its own line after a lead-in ("Observe the following
        # precautions." / "Failure to do so …", pp. 140-173, 180), also after a full line
        return True
    text = line.text
    word = text.split()[0] if text.split() else ""
    width = line.rect.width * len(word) / max(len(text), 1)
    return prev.room > width + 4


# ---------------------------------------------------------------- blocks

@dataclass
class Block:
    kind: str
    lines: list = field(default_factory=list)  # Markdown strings, one per printed line
    x0: float = 0.0  # text start (for continuation lines)
    page: int = 0
    extra: dict = field(default_factory=dict)
    paras: list = field(default_factory=list)  # later paragraphs inside a list item

    def text(self):
        return join_lines(self.lines)


def group_lines(items, in_box=False):
    """Group reading-ordered items into blocks. Lines join into paragraphs and list items."""
    blocks = []
    prev_line = None
    for it in items:
        if isinstance(it, str):  # page anchor marker
            blocks.append(Block("anchor", [it]))
            continue
        if isinstance(it, (Figure, Box, Table)):
            blocks.append(Block(type(it).__name__.lower(), extra={"obj": it}, page=it.page))
            prev_line = None
            continue
        line = it
        kind = classify(line)
        md = line_markdown(line)
        cur = next((b for b in reversed(blocks) if b.kind != "anchor"), None)
        gap = (line.rect.y0 - prev_line.rect.y1) if prev_line and prev_line.page == line.page else None
        # measured on the manual: inside a paragraph lines sit 0-2 pt apart at 9 pt and 2.4 pt at
        # 10 pt; paragraphs are 3-7 pt apart
        size = max((s.size for s in line.spans if s.font.startswith("Arial") and not s.sup), default=9)
        limit = 2.5 if size < 9.5 else 4.0
        tight = gap is not None and gap < limit and abs(line.rect.x0 - prev_line.rect.x0) < 60
        leading = tight  # the printed leading alone, before the looser cases below
        # same indent: under the previous line, or under the text of a step or bullet whose
        # first line carries an icon (p. 515 "Press ![<]" / "or ![>] to select")
        aligned = abs(line.rect.x0 - prev_line.rect.x0) < 1.5 if prev_line else False
        if prev_line and not aligned and cur is not None and cur.kind in ("step", "bullet", "subbullet"):
            aligned = abs(line.rect.x0 - cur.x0) < 1.5 and any(sp.raw for sp in prev_line.spans)
        in_item = cur is not None and cur.kind in ("bullet", "subbullet", "step") and abs(line.rect.x0 - cur.x0) < 4
        if (
            kind == "legend"
            and not line.first.text.startswith("`")
            and in_item
            and gap is not None
            and gap < 8
            and not line_markdown(prev_line).endswith(TERMINAL)
        ):
            kind = "text"  # an inline icon that happens to open a wrapped line of a step ("OK to set", p. 118)
        if gap is not None and not tight and gap < 8 and (aligned or in_item):
            # looser leading (e.g. around a boxed letter): same indent and a sentence that runs on
            prev_md = line_markdown(prev_line)
            glyph = any(sp.raw for sp in prev_line.spans + line.spans)  # a boxed letter widens the leading
            tight = not prev_md.endswith(TERMINAL) and (glyph or line_markdown(line)[:1].islower())
        if kind == "legend" and tight and line.first.text.startswith(("{{fig:", "`")) and cur is not None and cur.kind in ("text", "bullet", "subbullet", "step"):
            # an icon or boxed letter opening a printed line in mid-sentence ("set using the" /
            # "[icon] switch on the back door"): the sentence runs on, it is not a legend entry
            rest = line_markdown(Line(line.rect, line.spans[1:], line.page)) if len(line.spans) > 1 else ""
            # the icon sits at the paragraph's margin; an icon left of a hanging indent opens a
            # legend entry even when it is centred on the entry's second line (p. 61)
            at_margin = abs(line.rect.x0 - prev_line.rect.x0) < 2
            # the rest is lower case, or only punctuation follows: the sentence ends on the letter or
            # icon ("`D`.", p. 491; "back to [icon] or" / "[icon].", p. 213)
            if at_margin and not line_markdown(prev_line).endswith(TERMINAL) and (rest[:1].islower() or re.fullmatch(r"[.,;:)]*", rest) or (rest[:1] and rest[:1] in ".,;:")):
                kind = "text"
        # where the text proper starts: after a bullet symbol or a legend's boxed letter
        skip = 1 if kind == "step" else 0  # a step's grey number
        text_x = next(
            (s.x0 for s in [x for x in line.spans if x.text.strip()][skip:] if not s.raw and s.text.strip() not in "■●•▶"),
            None,
        )
        if text_x is None:  # only an icon after the bullet ("● ♫", p. 114): the text starts at the icon
            text_x = next(
                (s.x0 for s in [x for x in line.spans if x.text.strip()][skip:] if s.text.strip() not in "■●•▶"),
                line.rect.x0,
            )
        shown = [x for x in line.spans if x.text.strip()]
        if kind == "legend" and shown[0].text.startswith("`") and len(shown) > 1 and shown[1].raw:
            text_x = shown[1].x0  # "`A` ^ / v: Select ...": the entry's text starts at the icon after the letter

        if (
            kind == "legend"
            and not shown[0].text.startswith("`")
            and cur is not None
            and cur.kind == "legend"
            and cur.lines[0].startswith("`")
            and gap is not None
            and gap < 8
            and abs(line.rect.x0 - cur.x0) < 2
        ):
            # a second icon line indented under a lettered entry belongs to that entry (p. 110)
            cur.paras.append(("br", [md]))
            prev_line = line
            continue

        continues = False
        if cur is not None and kind in ("text", "boldtext", "lead", "h2", "h1") and cur.kind not in ("figure", "box", "table"):
            same_style = (kind in ("h1", "h2", "lead") and cur.kind == kind) or kind in ("text", "boldtext") or (kind == "lead" and cur.kind == "h3")
            if tight and same_style:
                if cur.kind in ("bullet", "subbullet", "step", "marker", "footnote", "legend") and kind != "boldtext":
                    continues = abs(line.rect.x0 - cur.x0) < 4 or line.rect.x0 > cur.x0 - 2
                    # an icon right after the bullet: the item wraps under the icon (p. 455 "● [icon]
                    # BSM (Blind Spot Monitor) (if" / "equipped)"); an item whose text opens with an
                    # icon wraps under the icon, not under the text after it ("1 [AUTO] The
                    # headlights, daytime" / "running lights", p. 213; "[arrow]: Shift the shift lever
                    # while push-" / "ing the …", p. 201)
                    icon_x = cur.extra.get("icon_x")
                    continues = (continues or abs(line.rect.x0 - cur.extra.get("item_x", cur.x0)) < 4
                                 or (icon_x is not None and leading and abs(line.rect.x0 - icon_x) < 2))
                elif cur.kind == "h3" and kind in ("boldtext", "lead"):
                    continues = True
                elif cur.kind in ("text", "boldtext", "lead", "h1", "h2") and cur.kind == kind:
                    continues = True
            elif line.col_top and cur.kind in ("text", "bullet", "subbullet", "step", "footnote", "legend") and kind == "text":
                # a paragraph running on from the previous column or page
                # a sentence runs on: no full stop before the break and a lower-case start after it
                last = cur.paras[-1][1] if cur.paras else cur.lines
                continues = bool(last) and not last[-1].endswith(TERMINAL) and md[:1].islower()
                if continues:
                    cur.x0 = line.rect.x0  # the item goes on in a new column: its text indent moves
            elif (
                not tight
                and kind == "text"
                and cur.kind in ("bullet", "subbullet", "step")
                and abs(line.rect.x0 - cur.x0) < 4
                and gap is not None
                and gap < 8
            ):
                # a further paragraph inside the same list item
                cur.paras.append(("para", [md]))
                prev_line = line
                continue
        if continues and kind == "text" and _hard_break(prev_line, line):
            # the print breaks the line after a sentence although the next word would fit
            cur.paras.append(("br", [md]))
            prev_line = line
            continue
        if continues:
            target = cur.paras[-1][1] if cur.paras else cur.lines
            # a page anchor that fell between the two halves moves inline, where the page turns
            anchors = []
            while blocks and blocks[-1].kind == "anchor" and blocks[-1] is not cur:
                anchors.insert(0, blocks.pop().lines[0])
            if anchors and target and target[-1].endswith("-") and md[:1].islower():
                # a word hyphenated across the page turn: the anchor goes after the whole word
                word, _, rest = md.partition(" ")
                md = " ".join([word] + anchors + ([rest] if rest else []))
            elif anchors:
                md = " ".join(anchors + [md])
            target.append(md)
        else:
            b = Block(kind, [md], x0=text_x, page=line.page)
            if kind in ("bullet", "subbullet") and len(shown) > 1 and shown[0].text.strip() in "●•" and shown[1].raw:
                b.extra["item_x"] = shown[1].x0
            opener = next((x for x in shown[skip:] if x.text.strip() not in "■●•▶"), None)
            opener = opener if kind in ("step", "bullet", "subbullet", "legend") else None
            if opener is not None and opener.text.startswith("{{fig:"):
                b.extra["icon_x"] = opener.x0
            if kind == "step":
                b.extra["num"] = line.first.text.strip()
                b.lines = [line_markdown(Line(line.rect, line.spans[1:], line.page)) if len(line.spans) > 1 else ""]
            blocks.append(b)
        prev_line = line
    return blocks


# ---------------------------------------------------------------- Markdown output

class Renderer:
    def __init__(self, links, figure_name, topic_path):
        self.links = links  # page -> (topic file path relative to manual root, title)
        self.figure_name = figure_name  # (page, index) -> (file name, alt)
        self.topic_path = topic_path  # current topic file, relative to manual root
        self.used_figures = []

    def _rel(self, target):
        return os.path.relpath(target, os.path.dirname(self.topic_path)).replace(os.sep, "/")

    def inline(self, text):
        def fig(m):
            name, alt = self.figure_name[(int(m[1]), int(m[2]))]
            self.used_figures.append(name)
            return f"![{alt}](figures/{name})"

        text = FIG_TOKEN.sub(fig, text)

        def xref(m):
            pages = [m[2]] + re.findall(r"\d+", m[3] or "")
            parts = []
            for i, p in enumerate(pages):
                label = f"P.{p}" if i == 0 else p
                target = self.links.get(int(p))
                parts.append(f"[{label}]({self._rel(target[0])}#page-{p})" if target else label)
            return (m[1] or "") + "→" + ", ".join(parts) + (m[4] or "")

        text = XREF.sub(xref, text)

        def bare(m):
            pages = [m[1]] + re.findall(r"\d+", m[2] or "")
            parts = []
            for i, p in enumerate(pages):
                label = f"P.{p}" if i == 0 else p
                target = self.links.get(int(p))
                parts.append(f"[{label}]({self._rel(target[0])}#page-{p})" if target else label)
            return ", ".join(parts)

        return BARE_XREF.sub(bare, text)

    def figure(self, f: Figure):
        name, alt = self.figure_name[(f.page, f.index)]
        self.used_figures.append(name)
        return f"![{alt}](figures/{name})"

    def table(self, t: Table):
        grid = {}
        for row, col, rs, cs, lines in t.cells:
            # paragraph gaps (cell_paragraphs) and printed line breaks (layout marks them with brk) become <br>
            parts = []
            for para in cell_paragraphs(lines):
                parts.append([])
                for ln in para:
                    if ln.brk and parts[-1]:
                        parts.append([])
                    # a cell bullet or marker is its own span: keep one space after it ("• When …")
                    parts[-1].append(re.sub(r"^([•▶●])\s*", r"\1 ", line_markdown(ln, strip_marker=False)))
            text = self.inline("<br>".join(join_lines(p) for p in parts))
            grid[(row, col)] = (rs, cs, text)
        spans = any(rs > 1 or cs > 1 for rs, cs, _ in grid.values())
        # a Markdown table always has a header row; a table printed without one is HTML
        if not spans and t.header:
            rows = []
            for r in range(t.rows):
                cells = [grid.get((r, c), (1, 1, ""))[2].replace("|", "\\|") for c in range(t.cols)]
                rows.append("| " + " | ".join(cells) + " |")
                if r == 0:
                    rows.append("|" + "---|" * t.cols)
            return "\n".join(rows)
        out = ["<table>"]
        for r in range(t.rows):
            cells = []
            for c in range(t.cols):
                if (r, c) not in grid:
                    continue
                rs, cs, text = grid[(r, c)]
                attrs = (f' rowspan="{rs}"' if rs > 1 else "") + (f' colspan="{cs}"' if cs > 1 else "")
                cells.append(f"<td{attrs}>{md_to_html(text)}</td>")
            if cells:
                out.append("<tr>" + "".join(cells) + "</tr>")
        out.append("</table>")
        return "\n".join(out)

    def _tail(self, b, pad):
        """Line breaks ("\\" + newline) and further paragraphs that follow a block's first lines."""
        out = ""
        for kind, lines in b.paras:
            sep = "\\\n" if kind == "br" else "\n\n"
            out += sep + pad + self.inline(join_lines(lines))
        return out

    def blocks(self, blocks, in_box=False):
        out = []
        parent_pad = 2  # a sub-bullet nests under the text of the item before it ("- " or "2. ")
        for b in blocks:
            k = b.kind
            if k == "anchor":
                out.append(b.lines[0])
            elif k == "h1":
                out.append("# " + self.inline(b.text()))
            elif k == "h2":
                out.append("## " + self.inline(b.text()))
            elif k == "h3":
                out.append(("#### " if in_box else "### ") + self.inline(b.text()))
            elif k == "lead":
                out.append("**" + self.inline(b.text()) + "**")
            elif k == "marker":
                out.append("**" + self.inline(b.text()) + "**")
            elif k in ("bullet", "subbullet", "step"):
                indent = " " * parent_pad if k == "subbullet" else ""
                mark = f'{b.extra.get("num", "1")}.' if k == "step" else "-"
                item = f"{indent}{mark} " + self.inline(b.text())
                pad = " " * (len(indent) + len(mark) + 1)
                if k != "subbullet":
                    parent_pad = len(mark) + 1
                item += self._tail(b, pad)
                out.append(item)
            elif k == "figure":
                out.append(self.figure(b.extra["obj"]))
            elif k == "table":
                out.append(self.table(b.extra["obj"]))
            elif k == "box":
                out.append(b.extra["md"])
            else:  # text, boldtext, footnote, legend
                out.append(self.inline(b.text()) + self._tail(b, ""))
        return _join_blocks(out, blocks)


CELL_PARAGRAPH_GAP = 0.35  # extra space between two text lines of a cell, in line heights, that starts a paragraph


def cell_paragraphs(lines):
    """Split a table cell's lines where the print leaves a paragraph gap (p. 368: "Foreign matter
    detected" / "If a metallic foreign object ..."). Icon lines never split."""
    out = []
    for ln in lines:
        prev = out[-1][-1] if out else None
        text = lambda x: not any(s.raw for s in x.spans)
        if prev is not None and text(prev) and text(ln) and ln.rect.y0 - prev.rect.y1 > CELL_PARAGRAPH_GAP * prev.rect.height:
            out.append([ln])
        elif out:
            out[-1].append(ln)
        else:
            out.append([ln])
    return out


def _join_blocks(chunks, blocks):
    """Blank line between blocks, except consecutive items of one list."""
    out = ""
    prev = None
    held = None  # a page anchor between two items of one list: it goes to the start of the next item
    items = ("bullet", "subbullet", "step")
    for i, (chunk, b) in enumerate(zip(chunks, blocks)):
        listy = b.kind in items
        if held and listy:
            chunk = re.sub(r"^(\s*(?:-|\d+\.) )", lambda m: m[1] + held, chunk, count=1)
            held = None
        if not out:
            out = chunk
        elif b.kind == "anchor" and prev in items and i + 1 < len(blocks) and blocks[i + 1].kind in items:
            held = chunk  # a standalone anchor line would end the list (p. 345: "1." / page turn / "2.")
            continue
        elif b.kind == "anchor":
            out += "\n\n" + chunk
        elif listy and prev in ("bullet", "subbullet", "step") and "\n\n" not in out.rsplit("\n", 1)[-1] and not out.endswith("</a>"):
            # (after a page anchor on its own line a blank line follows: "2." cannot interrupt a paragraph)
            out += "\n" + chunk
        else:
            out += "\n\n" + chunk
        if b.kind != "anchor":
            prev = b.kind
    return out


def md_to_html(text):
    """Minimal inline Markdown → HTML for table cells (images, code, bold)."""
    text = re.sub(r"!\[([^\]]*)\]\(([^)]+)\)", r'<img src="\2" alt="\1">', text)
    text = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r'<a href="\2">\1</a>', text)
    text = re.sub(r"`([^`]+)`", r"<code>\1</code>", text)
    return text.replace("\\*", "*")


def box_markdown(renderer, box_blocks, kind):
    alert = "CAUTION" if kind == "WARNING" else "WARNING"
    body = renderer.blocks(box_blocks, in_box=True)
    lines = [f"> [!{alert}]", f"> **{kind}**", ">"]
    lines += [("> " + ln) if ln else ">" for ln in body.split("\n")]
    return "\n".join(lines)


def heading_anchor(title):
    """GitHub's heading id for a title (used by the 'Top' link)."""
    t = title.lower()
    t = re.sub(r"[^\w\- ]", "", t)
    return t.replace(" ", "-")


__all__ = ["classify", "group_lines", "Renderer", "box_markdown", "slugify", "heading_anchor"]
