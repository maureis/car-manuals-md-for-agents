"""Review page for one built part: review/chapter-<n>/index.html (gitignored, throwaway).

Top: the "To check" list, from the owner's notes file (review/chapter-<n>/notes.md, one
"- pNN: text" bullet per item, written by the agent during the page review) followed by the
reader's automatic flags. Below: every page, its image with the final figures outlined, the
figures as published (name, alt text, size) and the page's Markdown.
"""

import html
import re
from pathlib import Path

import pymupdf

from kb import lint
from kb.layout import read_page

SCALE = 1.2  # page image: the 421 pt wide crop box -> ~506 px
STYLE = """body{font:14px system-ui;margin:20px;background:#f4f4f4;color:#222}
section{background:#fff;margin:0 0 24px;padding:12px}h2{margin:0 0 8px}
.row{display:flex;gap:20px;align-items:flex-start}.page{position:relative;flex:none;box-shadow:0 0 4px #999}
.page img{display:block}.box{position:absolute;border:2px solid;box-sizing:border-box}
.box span{background:#000;color:#fff;font-size:11px;padding:0 3px}.side{flex:1;min-width:0}
.figs{display:flex;flex-wrap:wrap;gap:12px;margin-bottom:12px}figure{margin:0;border:1px solid #ddd;padding:6px}
figure img{max-width:300px;display:block;margin-bottom:4px;background:repeating-conic-gradient(#eee 0 25%,#fff 0 50%) 0/12px 12px}
figcaption{font-size:12px;color:#555}code{color:#000;font-weight:600}
pre{white-space:pre-wrap;font:12px ui-monospace,monospace;background:#fafafa;border:1px solid #eee;padding:8px;max-height:520px;overflow:auto}
.check{background:#fff8e1;border-left:4px solid #f0a000}.check li{margin:4px 0}.flag{color:#a05a00}
.legend span{display:inline-block;width:12px;height:12px;border:2px solid;margin:0 4px -2px 10px}"""


def _figure_files(part_dir):
    """'p061-3' -> Path of its published file (descriptive suffix or not)."""
    out = {}
    for f in part_dir.rglob("figures/*.webp"):
        m = re.match(r"(p\d{3}-\d+)(?:-|\.)", f.name)
        if m:
            out[m[1]] = f
    return out


def _page_markdown(part_dir, pno):
    """Markdown of page pno: from its anchor to the next anchor, per topic file that holds it."""
    parts = []
    for md in sorted(part_dir.rglob("*.md")):
        text = md.read_text()
        m = re.search(rf'<a id="page-{pno}"></a>(.*?)(?=<a id="page-\d+"></a>|\n---\n\n⬅️|\Z)', text, re.S)
        if m:
            parts.append((md, m.group(1).strip()))
    return parts


def _alt(text, name):
    m = re.search(rf'!\[([^\]]*)\]\(figures/{re.escape(name)}\)|<img src="figures/{re.escape(name)}" alt="([^"]*)"', text)
    return (m[1] or m[2]) if m else ""


def _notes(path):
    items = []
    if path.exists():
        for line in path.read_text().splitlines():
            m = re.match(r"- p(\d+)(?:[–-](\d+))?: (.*)", line.strip())
            if m:
                items.append((int(m[1]), m[3]))
    return items


def build(args, build_mod):
    manual = build_mod.load_manual(args.manual_id)
    root = build_mod.manual_dir(args.manual_id)
    part = next(p for p in manual["parts"] if p["num"] == args.part)
    part_dir = root / part["slug"]
    out = build_mod.ROOT / "review" / f"chapter-{args.part}"
    (out / "pages").mkdir(parents=True, exist_ok=True)
    doc = pymupdf.open(args.pdf)
    first, last = build_mod.part_pages(manual, args.part, doc)
    files = _figure_files(part_dir)
    all_md = "\n".join(p.read_text() for p in part_dir.rglob("*.md"))

    sections, flags = [], []
    total_kb = sum(f.stat().st_size for f in files.values()) / 1024
    for pno in range(first, last + 1):
        page = doc[pno - 1]
        info = read_page(doc, pno)
        pix = page.get_pixmap(matrix=pymupdf.Matrix(SCALE, SCALE))
        img = out / "pages" / f"p{pno:03d}.png"
        pix.save(img)
        boxes, figs = [], []
        for f in info.figures:
            key = f"p{pno:03d}-{f.index}"
            path = files.get(key)
            colour = "#999" if path is None else ("#0a0" if f.framed else "#f70")
            r = f.rect
            boxes.append(
                f'<div class="box" style="left:{r.x0 * SCALE:.1f}px;top:{r.y0 * SCALE:.1f}px;'
                f'width:{r.width * SCALE:.1f}px;height:{r.height * SCALE:.1f}px;border-color:{colour}">'
                f"<span>{f.index}</span></div>"
            )
            if path is None:
                figs.append(f"<figure><figcaption>{f.index} · <code>{key}</code><br>not published</figcaption></figure>")
                continue
            rel = path.relative_to(build_mod.ROOT)
            figs.append(
                f'<figure><img src="../../{rel}"><figcaption>{f.index} · <code>{path.name}</code><br>'
                f'{"framed" if f.framed else "unframed"} · {path.stat().st_size / 1024:.0f} KB · '
                f"alt: {html.escape(_alt(all_md, path.name))}</figcaption></figure>"
            )
        for kind, msg in info.flags:
            if kind != "table":  # every table is listed in the owner's notes
                flags.append((pno, f"{kind}: {msg}"))
        md = "".join(
            f"<p><code>{md.relative_to(part_dir)}</code></p><pre>{html.escape(text)}</pre>"
            for md, text in _page_markdown(part_dir, pno)
        )
        sections.append(
            f'<section id="p{pno}"><h2>Page {pno} · {len([f for f in info.figures if f"p{pno:03d}-{f.index}" in files])} figure(s)</h2>'
            f'<div class="row"><div class="page" style="width:{pix.width}px;height:{pix.height}px">'
            f'<img src="pages/p{pno:03d}.png">{"".join(boxes)}</div>'
            f'<div class="side"><div class="figs">{"".join(figs)}</div>{md}</div></div></section>'
        )

    for md in sorted(part_dir.rglob("*.md")):
        flags += [(page or first, f"lint ({md.name}): {msg}") for page, msg in lint.check(md.read_text())]
    notes = _notes(out / "notes.md")
    items = "".join(f'<li><a href="#p{p}">p. {p}</a> {html.escape(t)}</li>' for p, t in notes)
    items += "".join(f'<li class="flag"><a href="#p{p}">p. {p}</a> {html.escape(t)}</li>' for p, t in flags)
    head = (
        f"<!doctype html><meta charset=utf-8><title>Review: chapter {args.part}</title><style>{STYLE}</style>"
        f"<h1>Review: {args.part} {html.escape(part['title'])}, pages {first}–{last}</h1>"
        f"<p>{len(files)} figures · WebP total {total_kb:.0f} KB · "
        f'<span class="legend"><span style="border-color:#0a0"></span>framed'
        f'<span style="border-color:#f70"></span>unframed<span style="border-color:#999"></span>not published</span></p>'
        f'<section class="check"><h2>To check ({len(notes) + len(flags)})</h2>'
        f"<p>Owner's notes first, then the reader's automatic flags (orange).</p><ol>{items}</ol></section>"
    )
    (out / "index.html").write_text(head + "".join(sections))
    print(f"{out / 'index.html'}: {last - first + 1} pages, {len(notes)} notes, {len(flags)} flags")
