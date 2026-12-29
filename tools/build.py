"""Car manuals for agents (in Markdown): builder.

  build.py init    <pdf> <manual-id> --toc 2-5 [--model ...]         write manual.json from the TOC
  build.py chapter <pdf> <manual-id> <part>  [--force]                draft one part (or front / back)
  build.py rename  <manual-id> <figure> <description> [--alt TEXT]    give a figure a descriptive name
  build.py relink  <pdf> <manual-id>                                  rewrite navigation and page links in place
  build.py show    <pdf> <manual-id> <page> [<page> ...]                render pages, print their Markdown
  build.py review  <pdf> <manual-id> <part>                           build review/chapter-<n>/index.html
  build.py check   <pdf> <manual-id>                                  check links and pages of the whole manual

Drafts are written once: a topic file that exists is left alone unless --force is given,
because drafts are corrected by hand afterwards (see docs/chapter-workflow.md).
"""

import argparse
import json
import os
import re
import sys
from pathlib import Path

import pymupdf

sys.path.insert(0, str(Path(__file__).parent))

from kb import figures, layout, render  # noqa: E402
from kb.layout import Box, Figure, Line, Table  # noqa: E402
from kb import anchors, lint, linktarget  # noqa: E402
from kb.text import slugify, title_matches  # noqa: E402
from kb.toc import parse_outline, parse_toc  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]


def manual_dir(manual_id):
    return ROOT / "manuals" / manual_id


def load_manual(manual_id):
    return json.loads((manual_dir(manual_id) / "manual.json").read_text())


MATTER = {"front": "Front matter", "back": "Back matter"}


def matter_part(manual, kind):
    """The front or back matter as a part without sections: its entries live directly in
    front-matter/ or back-matter/ (docs/conventions.md, "Manual folder")."""
    return {
        "num": kind,
        "title": MATTER[kind],
        "slug": f"{kind}-matter",
        "matter": True,
        "sections": [{"num": None, "title": None, "slug": None, "topics": manual.get(kind, [])}],
    }


def all_entries(manual):
    """[(part, section, topic)] in manual order: front matter, parts, back matter, including
    entries marked "omit" (left out of the repository on purpose, e.g. the alphabetical index)."""
    parts = [matter_part(manual, "front")] + manual["parts"] + [matter_part(manual, "back")]
    return [(p, s, t) for p in parts for s in p["sections"] for t in s["topics"]]


def pdf_links(manual):
    """manual.json "links": "pdf": the content was made with the PDF's own link destinations, so
    each page link already names the right file and relink keeps it."""
    return manual.get("links") == "pdf"


def unnumbered(manual):
    """Chapters have no numbers: a chapter is one file, or a folder with its own README."""
    return all(s.get("num") is None for p in manual["parts"] for s in p["sections"])


def topics_in_order(manual):
    """[(part, section, topic)] in manual order, without omitted entries."""
    return [o for o in all_entries(manual) if not o[2].get("omit")]


def topic_path(part, section, topic):
    if part.get("matter") or not section["slug"]:  # no section level, or a chapter that is one file
        return f'{part["slug"]}/{topic["slug"]}.md'
    return f'{part["slug"]}/{section["slug"]}/{topic["slug"]}.md'


def find_part(manual, num):
    """A part by its number, or the front/back matter by "front"/"back"."""
    if num in MATTER:
        return matter_part(manual, num)
    return next(p for p in manual["parts"] if p["num"] == int(num))


def page_links(manual, doc=None):
    """page -> (topic path, title) of the topic at the top of that page (the fallback target;
    relink picks among the topics sharing a page with kb.linktarget).

    A page where one topic ends and the next begins links to the ending topic, unless the
    new topic's title opens the page (checked in the PDF when doc is given). Pages of an
    omitted entry get no target.
    """
    entries = all_entries(manual)
    links = {}
    for i, (p, s, t) in enumerate(entries):
        if t.get("omit"):
            continue
        end = entries[i + 1][2]["page"] if i + 1 < len(entries) else manual["page_count"] + 1
        for page in range(t["page"], max(end, t["page"] + 1)):
            links[page] = (topic_path(p, s, t), t["title"])
    order = topics_in_order(manual)
    if pdf_links(manual):
        return links
    for i, (p, s, t) in enumerate(order):
        if i and order[i - 1][2]["page"] < t["page"] and doc is not None and not _title_opens_page(doc, t["page"]):
            links[t["page"]] = (topic_path(*order[i - 1]), order[i - 1][2]["title"])
    return links


def _title_opens_page(doc, pno):
    """True when a topic title (white Arial Black in the pink bar) is the first thing on the page."""
    page = doc[pno - 1]
    for b in page.get_text("dict")["blocks"]:
        for ln in b.get("lines", []):
            for sp in ln["spans"]:
                if sp["text"].strip() and sp["font"].startswith("ArialBlack") and sp["color"] == 0xFFFFFF:
                    return sp["bbox"][1] < 45 and sp["bbox"][0] < page.rect.width / 2
    return False


# ---------------------------------------------------------------- init

def cmd_init(args):
    doc = pymupdf.open(args.pdf)
    a, b = (int(x) for x in args.toc.split("-"))
    toc = parse_outline(doc) if args.outline else parse_toc(doc, list(range(a, b + 1)))
    first = doc[0].get_text()
    pub = re.search(r"\b(P[A-Z0-9]{4}-[A-Z0-9]{5}-[A-Z]{2})\b", first)
    lo = re.search(r"L/O\s*([\d/]+)", first)
    # cover-page guesses (Toyota-style publication number "PZ49X-12T06-EN" and "L/O" issue date);
    # pass --model/--publication/--issue/--title for other manuals
    data = {
        "id": args.manual_id,
        "title": args.title,
        "model": args.model or "",
        "publication": args.publication or (pub[1] if pub else ""),
        "issue": args.issue or (lo[1] if lo else ""),
        "page_count": doc.page_count,
        "toc_pages": [a, b],
        # this layout: see kb/single.py; "body" is what `check` compares line by line
        **({"links": "pdf", "reader": "single-column", "body": [30, 568, 395]} if args.outline else {}),
        "front": toc["front"],
        "parts": toc["parts"],
        "back": toc["back"],
    }
    out = manual_dir(args.manual_id)
    out.mkdir(parents=True, exist_ok=True)
    (out / "manual.json").write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n")
    print(f"wrote {out / 'manual.json'}: {sum(len(s['topics']) for p in toc['parts'] for s in p['sections'])} topics")


# ---------------------------------------------------------------- chapter

def is_contents_page(doc, pno):
    """A part title page: its contents list has dot leaders to page numbers ("Trailer towing ....187")."""
    return len(re.findall(r"\.{4,}\s*\d{1,3}\s*$", doc[pno - 1].get_text(), re.M)) >= 3


def matter_pages(manual, kind, doc=None):
    """Content pages of the front or back matter.

    Front: its first entry .. the page before part 1's title page. Back: its first entry ..
    the page before the first omitted entry (or the last page).
    """
    entries = manual.get(kind, [])
    first = entries[0]["page"]
    if "last_page" in manual:  # no part title pages; an entry gives its last page
        return first, entries[-1].get("last", entries[-1]["page"])
    if kind == "front":
        last = manual["parts"][0]["sections"][0]["topics"][0]["page"] - 2
        while doc is not None and last > first and is_contents_page(doc, last):
            last -= 1
    else:
        omitted = [e["page"] for e in entries if e.get("omit")]
        last = omitted[0] - 1 if omitted else manual["page_count"]
    return first, last


def part_pages(manual, num, doc=None):
    """Content pages of a part: first topic page .. the page before the next part's title page.

    A part title page usually is the single page before the part's first topic; its contents
    list may run over two pages (part 4: pp. 177-178), which is checked in the PDF when doc is given.

    After the last part, the back matter may open with its own title page listing its entries
    (p. 531 "Index"); given the document, that page is left out too.
    """
    if num in MATTER:
        return matter_pages(manual, num, doc)
    parts = manual["parts"]
    if "last_page" in manual:
        starts = [p["sections"][0]["page"] for p in parts] + [manual["last_page"] + 1]
        return starts[int(num) - 1], starts[int(num)] - 1
    idx = next(i for i, p in enumerate(parts) if p["num"] == int(num))
    first = parts[idx]["sections"][0]["topics"][0]["page"]
    if idx + 1 < len(parts):
        last = parts[idx + 1]["sections"][0]["topics"][0]["page"] - 2
        while doc is not None and last > first and is_contents_page(doc, last):
            last -= 1
    else:
        last = manual["back"][0]["page"] - 1 if manual["back"] else manual["page_count"]
        if manual["back"] and doc is not None and is_back_title_page(doc[last - 1], manual["back"]):
            last -= 1
    return first, last


def is_back_title_page(page, back):
    """True when the page is a contents list (dot leaders) that names the first back matter entry
    with its page. Entries the table of contents does not list (certification pages added to
    manual.json by hand) are not on it."""
    raw = page.get_text()
    text = re.sub(r"\s+", " ", raw)
    first = back[0]
    return bool(re.search(r"\.{4,}", raw)) and str(first["page"]) in text and first["title"].split()[0] in text


def nav(order, i):
    """Markdown links to the previous and next topic in manual order ("—" at either end)."""
    here = os.path.dirname(topic_path(*order[i]))

    def link(j):
        if j < 0 or j >= len(order):
            return "—"
        target = topic_path(*order[j])
        return f"[{order[j][2]['title']}]({os.path.relpath(target, here)})"

    return link(i - 1), link(i + 1)


def nav_blocks(order, idx, pages, top):
    """Top (breadcrumb + previous/next table) and bottom (previous/top/next table) navigation."""
    p, s, _ = order[idx]
    prev, nxt = nav(order, idx)
    span = f"page {pages[0]}" if pages[0] == pages[-1] else f"pages {pages[0]}–{pages[-1]}"
    if not p.get("matter") and s.get("num") is None:
        index, part = ("../../INDEX.md", "../README.md") if s["slug"] else ("../INDEX.md", "README.md")
        crumb = f"📚 [Index]({index}) › [{p['title']}]({part})"
        if s["slug"]:
            crumb += f" › [{s['title']}](README.md)"
    elif p.get("matter"):  # no chapter page: the breadcrumb names the matter without a link
        crumb = f"📚 [Index](../INDEX.md) › {p['title']}"
    else:
        crumb = (
            f"📚 [Index](../../INDEX.md) › [{p['num']} {p['title']}](../README.md) › "
            f"[{s['num']}. {s['title']}](../README.md#{render.heading_anchor(s['num'] + '. ' + s['title'])})"
        )
    head = f"{crumb} · {span}\n\n| ⬅️ Previous | Next ➡️ |\n|:---|---:|\n| {prev} | {nxt} |"
    foot = f"---\n\n| ⬅️ Previous | ⬆️ Top | Next ➡️ |\n|:---|:---:|---:|\n| {prev} | [Top](#{top}) | {nxt} |\n"
    return head, foot


def build_flow(doc, first, last):
    """Items of all pages in reading order with page anchors, plus per-page info."""
    flow, infos = [], {}
    for pno in range(first, last + 1):
        info = layout.read_page(doc, pno)
        infos[pno] = info
        flow.append(f'<a id="page-{pno}"></a>')
        flow.extend(info.items)
    return flow, infos


def split_topics(flow, topics):
    """Cut the flow at each topic title (an h1 line). Returns [(topic, items)]."""
    out = []
    cur = None
    pending_anchor = None
    wanted = [t for t in topics]
    k = 0
    for it in flow:
        if isinstance(it, str):
            pending_anchor = it
            if cur is not None:
                cur[1].append(it)
            continue
        if isinstance(it, Line) and render.classify(it) == "h1" and k < len(wanted):
            # compare without footnote marks ("eCall*1, 2"); wrapped titles show only their first line
            title = "".join(sp.text for sp in it.spans if not sp.sup)
            if title_matches(title, wanted[k][2]["title"]):
                if cur is not None and cur[1] and cur[1][-1] == pending_anchor:
                    cur[1].pop()  # the page starts with the next topic: its anchor belongs there only
                cur = (wanted[k], [])
                out.append(cur)
                k += 1
                if pending_anchor and (not cur[1] or cur[1][-1] != pending_anchor):
                    cur[1].append(pending_anchor)
        if cur is None:
            continue
        cur[1].append(it)
    if k != len(wanted):
        missing = [t[2]["title"] for t in wanted[k:]]
        raise SystemExit(f"topic titles not found in the pages: {missing}")
    return out


def merge_boxes(items):
    """Join a box without its own label to the box before it (a box running on across a column or page)."""
    out = []
    for it in items:
        if isinstance(it, Box) and not it.headed:
            j = len(out) - 1
            moved = []
            while j >= 0 and isinstance(out[j], str):
                moved.insert(0, out[j])
                j -= 1
            if j >= 0 and isinstance(out[j], Box) and out[j].kind == it.kind:
                prev = out[j]
                del out[j + 1 :]
                prev.items += moved + it.items
                continue
        out.append(it)
    return out


def render_topic(manual, order, idx, items, figure_name, links):
    p, s, t = order[idx]
    path = topic_path(p, s, t)
    r = render.Renderer(links, figure_name, path)
    items = merge_boxes(items)
    # boxes are rendered first (they hold their own lines)
    for it in items:
        if isinstance(it, Box):
            it.md = render.box_markdown(r, render.group_lines(it.items, in_box=True), it.kind)
    blocks = render.group_lines(items)
    for b in blocks:
        if b.kind == "box":
            b.extra["md"] = b.extra["obj"].md
    body = r.blocks(blocks)
    pages = sorted({it.page for it in items if not isinstance(it, str)})
    title_line = next((ln for ln in body.split("\n") if ln.startswith("# ")), "# " + t["title"])
    top = render.heading_anchor(title_line[2:].replace("\\", ""))
    head, foot = nav_blocks(order, idx, pages, top)
    figs = list(dict.fromkeys(r.used_figures))
    front = ["---", f"title: {json.dumps(t['title'], ensure_ascii=False)}"]
    if p.get("matter"):
        front.append(f"part: {json.dumps(p['title'])}")
    else:
        front += [
            f"part: {json.dumps(str(p['num']) + ' ' + p['title'], ensure_ascii=False)}",
            f"section: {json.dumps(s['num'] + '. ' + s['title'], ensure_ascii=False)}",
        ]
    front += [f"pages: [{pages[0]}, {pages[-1]}]", "---"]
    doc = "\n".join(front) + "\n\n" + head + "\n\n" + body + "\n\n" + foot
    return path, doc, figs


def cmd_chapter(args):
    doc = pymupdf.open(args.pdf)
    manual = load_manual(args.manual_id)
    if manual.get("reader") == "single-column":
        return chapter_single(args, doc, manual)
    if pdf_links(manual):
        sys.exit("the page reader here does not know this manual's layout; edit its files directly")
    root = manual_dir(args.manual_id)
    first, last = part_pages(manual, args.part, doc)
    order = topics_in_order(manual)
    slug = find_part(manual, args.part)["slug"]
    mine = [(i, o) for i, o in enumerate(order) if o[0]["slug"] == slug]
    flow, infos = build_flow(doc, first, last)
    split = split_topics(flow, [o for _, o in mine])

    # figure names: p<page>-<n>; the section folder of the topic that places the figure
    figure_name = {}
    for info in infos.values():
        for f in info.figures:
            f.name = f"p{f.page:03d}-{f.index}.webp"
            figure_name[(f.page, f.index)] = (f.name, f"Figure, page {f.page}")

    links = page_links(manual, doc)
    written = 0
    for (idx, (p, s, t)), (_, items) in zip(mine, split):
        path, text, figs = render_topic(manual, order, idx, items, figure_name, links)
        out = root / path
        out.parent.mkdir(parents=True, exist_ok=True)
        if out.exists() and not args.force:
            print(f"skip {path} (exists; --force to overwrite)")
            continue
        out.write_text(text)
        written += 1
        fig_dir = out.parent / "figures"
        fig_dir.mkdir(exist_ok=True)
        for name in figs:
            m = re.match(r"p(\d+)-(\d+)", name)
            pno, index = int(m[1]), int(m[2])
            f = next(f for f in infos[pno].figures if f.index == index)
            data, _ = figures.export_webp(doc, pno - 1, f.rect)
            (fig_dir / name).write_bytes(data)
    print(f"part {args.part}: pages {first}-{last}, {len(split)} topics, {written} written")
    unplaced = [f.name for info in infos.values() for f in info.figures if not any(f.name in (root / topic_path(*o)).read_text() for _, o in mine if (root / topic_path(*o)).exists())]
    if unplaced:
        print("figures not placed in any topic:", unplaced)
    if args.no_relink:
        return
    pending = relink(manual, doc, root)  # also resolves earlier chapters' links into this one
    print(f"{len(pending)} pending page links (target not built yet)")
    for _, o in mine:  # after relink, which also moves page anchors out of blocks
        f = root / topic_path(*o)
        for page, msg in lint.check(f.read_text()) if f.exists() else []:
            print(f"lint p.{page} {f.name}: {msg}")


def chapter_single(args, doc, manual):
    """Draft a part of a manual set in one column (kb/single.py): a topic is a range of pages."""
    from kb import single

    root = manual_dir(args.manual_id)
    first, last = part_pages(manual, args.part, doc)
    order = topics_in_order(manual)
    slug = find_part(manual, args.part)["slug"]
    mine = [(i, o) for i, o in enumerate(order) if o[0]["slug"] == slug]
    names = json.loads(Path(args.names).read_text()) if args.names else {}
    links, cache, unnamed = page_links(manual, doc), {}, {}
    # a printed reference to a part title page opens the part's README, which stands in for it
    titles = {p["sections"][0]["topics"][0]["page"] - 1: p["slug"] for p in manual["parts"]}
    blank = lambda n: len(doc[n - 1].get_text().split()) <= 12 and not doc[n - 1].get_images()
    for k, (idx, (p, s, t)) in enumerate(mine):
        path = topic_path(p, s, t)
        out = root / path
        if out.exists() and not args.force:
            print(f"skip {path} (exists; --force to overwrite)")
            continue
        end = mine[k + 1][1][2]["page"] - 1 if k + 1 < len(mine) else last
        while k + 1 == len(mine) and end > t["page"] and blank(end):
            end -= 1
        used, boxed = {}, set()

        def target(page):
            here = os.path.dirname(path)
            if page in titles:
                return os.path.relpath(f"{titles[page]}/README.md", here)
            return f"{os.path.relpath(links[page][0], here)}#page-{page}"

        def figure(page, index):
            base = f"p{page:03d}-{index}"
            digest = cache[page].digest[index]
            alt = names.get(base) or names.get(digest)
            if not alt:
                unnamed.setdefault(digest or base, base)
            if alt and alt.startswith("`"):
                boxed.add((page, index))
                return None, alt
            used[(page, index)] = f"{base}-{slugify(alt)}.webp" if alt else f"{base}.webp"
            return used[(page, index)], alt or f"Figure, page {page}"

        if p.get("matter") and t["title"] == "Index":
            body, flags = single.index_body(doc, t["page"], end, target), []
        else:
            body, flags = single.topic_body(doc, t["page"], end, target, figure, cache)
        for page, msg in flags:
            print(f"note p.{page}: {msg}")
        shown = end
        while shown > t["page"] and blank(shown):  # a blank page keeps its anchor, not its number
            shown -= 1
        title_line = next((ln for ln in body.split("\n") if ln.startswith("# ")), "# " + t["title"])
        top = render.heading_anchor(title_line[2:].replace("\\", ""))
        head, foot = nav_blocks(order, idx, [t["page"], shown], top)
        front = ["---", f"title: {json.dumps(t['title'], ensure_ascii=False)}"]
        if p.get("matter"):
            front.append(f"part: {json.dumps(p['title'])}")
        else:
            front += [f"part: {json.dumps(str(p['num']) + ' ' + p['title'], ensure_ascii=False)}",
                      f"section: {json.dumps(s['num'] + '. ' + s['title'], ensure_ascii=False)}"]
        front += [f"pages: [{t['page']}, {shown}]", "---"]
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text("\n".join(front) + "\n\n" + head + "\n\n" + body + "\n\n" + foot)
        for old in (out.parent / "figures").glob("*.webp"):  # an earlier draft's figures of these pages
            if t["page"] <= int(old.name[1:4]) <= end:
                old.unlink()
        for (page, index), name in used.items():
            (out.parent / "figures").mkdir(exist_ok=True)
            data, _ = figures.export_webp(doc, page - 1, cache[page].rect_of[index], icon=cache[page].digest[index] is not None)
            (out.parent / "figures" / name).write_bytes(data)
        lost = [i for n in range(t["page"], end + 1) if n in cache for i in cache[n].rect_of if (n, i) not in used and (n, i) not in boxed]
        if lost:
            print(f"figures not placed in {path}: {lost}")
    print(f"part {args.part}: pages {first}-{last}, {len(mine)} topics")
    if "text" in cache:
        print("line-end hyphens:", "; ".join(f"{a} ({v})" for (a, _), v in sorted(cache["text"].joins.items()) if v != "joined"))
    if unnamed:
        print(f"{len(unnamed)} pictures without a description:", unnamed)
    if args.no_relink:
        return
    pending = relink(manual, doc, root)
    print(f"{len(pending)} pending page links (target not built yet)")
    for _, o in mine:
        f = root / topic_path(*o)
        for page, msg in lint.check(f.read_text()):
            print(f"lint p.{page} {f.name}: {msg}")


# ---------------------------------------------------------------- rename

def cmd_rename(args):
    root = manual_dir(args.manual_id)
    old = args.figure if args.figure.endswith(".webp") else args.figure + ".webp"
    base = re.match(r"(p\d{3}-\d+)", old)[1]
    new = f"{base}-{slugify(args.description)}.webp"
    hits = list(root.rglob(old))
    if len(hits) != 1:
        raise SystemExit(f"expected one {old}, found {len(hits)}")
    src = hits[0]
    src.rename(src.with_name(new))
    for md in src.parent.parent.glob("*.md"):
        text = md.read_text()
        if old in text:
            text = text.replace(f"figures/{old}", f"figures/{new}").replace(old, new)
            if args.alt:
                text = re.sub(rf"!\[[^\]]*\]\(figures/{re.escape(new)}\)", f"![{args.alt}](figures/{new})", text)
                text = re.sub(rf'<img src="figures/{re.escape(new)}" alt="[^"]*">', f'<img src="figures/{new}" alt="{args.alt}">', text)
            md.write_text(text)
    print(f"{old} -> {new}")


# ---------------------------------------------------------------- relink

MD_PAGE_LINK = re.compile(r'\[([^\]]+)\]\(([^)\s#]*)#page-(\d+)(?: "pending")?\)')
HTML_PAGE_LINK = re.compile(r'<a href="([^"#]*)#page-(\d+)"(?: title="pending")?>')


def topic_pages(path):
    """(first, last) page from a built topic's front matter."""
    m = re.search(r"^pages: \[(\d+), (\d+)\]", path.read_text(), re.M)
    return int(m[1]), int(m[2])


def write_chapter_readmes(manual, root):
    """README.md of each part (its chapters) and of each chapter split into topic files (its
    topics). Topics below a split chapter are listed only there, not in INDEX."""
    for p in manual["parts"]:
        rows, whole = [], []
        for s in p["sections"]:
            files = [root / topic_path(p, s, t) for t in s["topics"]]
            if not all(f.exists() for f in files):
                continue
            spans = [topic_pages(f) for f in files]
            links = [(t["title"], f.name, *r) for t, f, r in zip(s["topics"], files, spans)]
            whole += spans
            if s["slug"]:
                write_readme(root / p["slug"] / s["slug"], s["title"], f"[Index](../../INDEX.md) › [{p['title']}](../README.md)", links)
                rows.append((s["title"], f"{s['slug']}/README.md", spans[0][0], max(b for _, b in spans)))
            else:
                rows += links
        if rows:
            write_readme(root / p["slug"], p["title"], "[Index](../INDEX.md)", rows)


def write_readme(folder, title, crumb, rows):
    span = lambda a, b: f"p. {a}" if a == b else f"pp. {a}–{b}"
    a, b = rows[0][2], max(r[3] for r in rows)
    out = [f"# {title}", "", f"📚 {crumb} · {'page' if a == b else 'pages'} {a if a == b else f'{a}–{b}'}", ""]
    out += [f"- [{t}]({href}), {span(x, y)}" for t, href, x, y in rows]
    (folder / "README.md").write_text("\n".join(out) + "\n")


def write_part_readme(part, root):
    """Chapter page part/README.md: the part's contents, one list of topics per section.

    Section headings "## 1-1. For safe use" get GitHub's id "1-1-for-safe-use", the target of
    the breadcrumb in every topic file.
    """
    pages = [topic_pages(root / topic_path(part, s, t)) for s in part["sections"] for t in s["topics"]]
    out = [f"# {part['num']} {part['title']}", "", f"📚 [Index](../INDEX.md) · pages {pages[0][0]}–{max(p[1] for p in pages)}"]
    for s in part["sections"]:
        out += ["", f"## {s['num']}. {s['title']}", ""]
        for t in s["topics"]:
            a, b = topic_pages(root / topic_path(part, s, t))
            span = f"p. {a}" if a == b else f"pp. {a}–{b}"
            out.append(f"- [{t['title']}]({s['slug']}/{t['slug']}.md), {span}")
    (root / part["slug"] / "README.md").write_text("\n".join(out) + "\n")


def link_index_parts(manual, root):
    """INDEX.md part headings link to their chapter page once it exists."""
    f = root / "INDEX.md"
    if not f.exists():
        return
    text = f.read_text()
    for p in manual["parts"]:
        if (root / p["slug"] / "README.md").exists():
            text = re.sub(rf"^## {p['num']} {re.escape(p['title'])}$", f"## [{p['num']} {p['title']}]({p['slug']}/README.md)", text, flags=re.M)
    f.write_text(text)


def relink(manual, doc, root):
    """Rewrite navigation and page links of every built topic in place; return pending links.

    A page link whose target file or page anchor does not exist yet gets the title "pending"
    (Markdown) or title="pending" (HTML), so it can be found and is resolved by a later run.
    """
    order = topics_in_order(manual)
    links = page_links(manual, doc)
    index = {topic_path(*o): i for i, o in enumerate(order)}
    if unnumbered(manual):
        write_chapter_readmes(manual, root)
    for p in [] if unnumbered(manual) else manual["parts"]:
        if all((root / topic_path(p, s, t)).exists() for s in p["sections"] for t in s["topics"]):
            write_part_readme(p, root)
    if not unnumbered(manual):
        link_index_parts(manual, root)
    texts = {}

    def has_anchor(path, page):
        if path not in texts:
            f = root / path
            texts[path] = f.read_text() if f.exists() else None
        return texts[path] is not None and f'<a id="page-{page}"></a>' in texts[path]

    start = {topic_path(*o): o[2]["page"] for o in order}
    title = {topic_path(*o): o[2]["title"] for o in order}
    on_page = {}

    def topics_on(page):
        """[(path, headings on the page, starts here)] of every built topic with the page's anchor."""
        if page not in on_page:
            on_page[page] = []
            for p in index:
                if has_anchor(p, page):
                    labels = linktarget.labels_on_page(texts[p], page, start[p] == page, title[p])
                    on_page[page].append((p, labels, start[p] == page))
        return on_page[page]

    pending = []
    for path, i in index.items():
        f = root / path
        if not f.exists():
            continue
        text = f.read_text()
        here = os.path.dirname(path)
        line, previous, parent = "", "", ""

        def target(page, pos, rel=""):
            page = int(page)
            if pdf_links(manual):
                return rel, not has_anchor(os.path.normpath(os.path.join(here, rel)), page)
            dest = links.get(page)
            if dest is None:
                return None, True
            dest = dest[0]
            cands = topics_on(page)
            if len(cands) > 1:  # a page shared by topics: the one the words before the link mean
                nested = parent if re.match(r"(> ?)*\s+[-*] ", line) else ""
                dest = linktarget.choose(linktarget.context(line, pos, previous), cands, dest, nested)
            return os.path.relpath(dest, here), not has_anchor(dest, page)

        def md_link(m):
            rel, missing = target(m[3], m.start(), m[2])
            if rel is None:
                return m[0]
            if missing:
                pending.append((path, m[3]))
            return f'[{m[1]}]({rel}#page-{m[3]}{" \"pending\"" if missing else ""})'

        def html_link(m):
            rel, missing = target(m[2], m.start(), m[1])
            if rel is None:
                return m[0]
            if missing:
                pending.append((path, m[2]))
            return f'<a href="{rel}#page-{m[2]}"{" title=\"pending\"" if missing else ""}>'

        front_end = text.index("\n---\n", 4) + 5
        body_start = re.search(r'^(<a id="page-\d+"></a>|# )', text[front_end:], re.M).start() + front_end
        foot_start = text.rindex("\n---\n\n") + 1
        body = text[body_start:foot_start].rstrip()
        body = anchors.hoist(body)  # page anchors stay outside blocks (docs/conventions.md)
        out = []
        for line in body.split("\n"):
            # both link forms read positions in the original line
            done = MD_PAGE_LINK.sub(md_link, line)
            if done != line:
                line = done
            out.append(HTML_PAGE_LINK.sub(html_link, line))
            if out[-1].strip(" >"):
                previous = out[-1]
            if re.match(r"(> ?)*[-*] ", out[-1]):
                parent = out[-1]  # the item that indented items below belong to
            elif out[-1].strip(" >") and not out[-1].startswith((" ", "\t")):
                parent = ""
        body = "\n".join(out)
        pages = [int(x) for x in re.search(r"^pages: \[(\d+), (\d+)\]", text, re.M).groups()]
        top = re.search(r"\[Top\]\(#([^)]+)\)", text[foot_start:])[1]
        head, foot = nav_blocks(order, i, pages, top)
        new = text[:front_end] + "\n" + head + "\n\n" + body + "\n\n" + foot
        if new != text:
            f.write_text(new)
    return pending


def cmd_relink(args):
    root = manual_dir(args.manual_id)
    pending = relink(load_manual(args.manual_id), pymupdf.open(args.pdf), root)
    print(f"{len(pending)} pending page links (target not built yet)")


def cmd_check(args):
    """Check links and pages of the whole manual against the PDF; exit 1 on any finding."""
    from kb import check

    stats, issues = check.run(load_manual(args.manual_id), pymupdf.open(args.pdf), manual_dir(args.manual_id))
    for k, v in stats.items():
        print(f"{k}: {v}")
    for k, found in issues.items():
        print(f"\n{k}: {len(found)}")
        for x in found[:50]:
            print(f"  {x}")
    print("\nno findings" if not issues else f"\n{sum(map(len, issues.values()))} findings")
    sys.exit(1 if issues else 0)


# ---------------------------------------------------------------- show

def cmd_show(args):
    """Render pages to review/pages/ and print their Markdown, for the page-by-page check."""
    from kb.review import _page_markdown

    doc = pymupdf.open(args.pdf)
    root = manual_dir(args.manual_id)
    out = ROOT / "review" / "pages"
    out.mkdir(parents=True, exist_ok=True)
    for pno in args.pages:
        png = out / f"p{pno:03d}.png"
        doc[pno - 1].get_pixmap(matrix=pymupdf.Matrix(1.35, 1.35)).save(png)
        print(f"===== page {pno}: image {png}")
        for md, text in _page_markdown(root, pno):
            print(f"----- {md.relative_to(root)}")
            print(text)


# ---------------------------------------------------------------- main

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("init")
    a.add_argument("pdf")
    a.add_argument("manual_id")
    a.add_argument("--toc", required=True, help="printed TOC pages, e.g. 2-5")
    a.add_argument("--outline", action="store_true",
                   help="take the contents from the PDF bookmarks and use the single-column reader (kb/single.py)")
    a.add_argument("--title", default="Owner's Manual")
    a.add_argument("--model", help="model as printed on the cover, e.g. \"Corolla HEV HB-TS\"")
    a.add_argument("--publication", help="publication number (guessed from the cover if omitted)")
    a.add_argument("--issue", help="issue date (guessed from the cover if omitted)")
    a.set_defaults(fn=cmd_init)
    c = sub.add_parser("chapter")
    c.add_argument("pdf")
    c.add_argument("manual_id")
    c.add_argument("part", help="part number, or front / back for the front or back matter")
    c.add_argument("--force", action="store_true")
    c.add_argument("--no-relink", action="store_true",
                   help="write only this part's files, so parts can be drafted at the same time; "
                        "run relink once afterwards")
    c.add_argument("--names", help="single-column reader: JSON of figure descriptions by name (p017-2) or image digest")
    c.set_defaults(fn=cmd_chapter)
    r = sub.add_parser("rename")
    r.add_argument("manual_id")
    r.add_argument("figure")
    r.add_argument("description")
    r.add_argument("--alt")
    r.set_defaults(fn=cmd_rename)
    k = sub.add_parser("relink", help="rewrite navigation and page links of all built topics in place")
    k.add_argument("pdf")
    k.add_argument("manual_id")
    k.set_defaults(fn=cmd_relink)
    h = sub.add_parser("check", help="check links and pages of the whole manual against the PDF")
    h.add_argument("pdf")
    h.add_argument("manual_id")
    h.set_defaults(fn=cmd_check)
    w = sub.add_parser("show", help="render pages and print their Markdown")
    w.add_argument("pdf")
    w.add_argument("manual_id")
    w.add_argument("pages", type=int, nargs="+")
    w.set_defaults(fn=cmd_show)
    v = sub.add_parser("review")
    v.add_argument("pdf")
    v.add_argument("manual_id")
    v.add_argument("part", help="part number, or front / back")
    v.set_defaults(fn=lambda a: __import__("kb.review", fromlist=["x"]).build(a, sys.modules[__name__]))
    args = ap.parse_args()
    args.fn(args)


if __name__ == "__main__":
    main()
