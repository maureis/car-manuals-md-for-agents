"""Whole-manual check of links and pages against the PDF (`build.py check`).

Checks the repository's own output, so it does not depend on the make: link targets, page links
against the topic page ranges, page anchors, figures, INDEX and README ranges, the text after
each page anchor on its PDF page, and every printed cross-reference having a link. The only
manual-specific input is how cross-references are printed: `"xref"` in manual.json, a regular
expression whose first group is the page and whose optional second group holds further pages
(", 136, 140"). Default: Toyota's "→P.200".
"""

import html
import os
import re
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

TOYOTA_XREF = r"P\.(\d{1,4})((?:\s*,\s*\d{1,4})*)"
BLANK_PAGE_WORDS = 12  # a page with this few words holds no content (running header, page number)

ANCHOR_LINE = re.compile(r'\s*<a id="page-(\d+)"></a>\s*')
MD_LINK = re.compile(r'(!?)\[((?:[^\[\]]|\[[^\]]*\])*)\]\(([^)\s]*)(?: "[^"]*")?\)')
HTML_LINK = re.compile(r'<a href="([^"]*)"[^>]*>([^<]*)</a>')
IMG = re.compile(r'(?:!\[[^\]]*\]\(|<img src=")([^)"]+\.webp)')


def _heading_id(text):
    """GitHub-style id of a heading (an icon at its start adds nothing: GitHub drops images)."""
    text = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", text)
    text = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", text)
    return re.sub(r"[^\w\- ]", "", text.lower().strip()).replace(" ", "-")


def _norm(s):
    """Letters and digits only, for comparing Markdown with PDF text."""
    s = unicodedata.normalize("NFKC", s)
    s = re.sub(r"!\[[^\]]*\]\([^)]*\)|`[A-Z0-9]{1,2}`|^\s*(\d+\.|[-*])\s", " ", s)
    s = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", s)
    s = re.sub(r"<[^>]+>|[`*\\>#|]", " ", s)
    return re.sub(r"[^a-z0-9]+", "", s.lower())


def omitted_pages(text, key="omitted_pages"):
    """Pages listed in a topic's front matter as left out: omitted_pages: "551–558, 614"."""
    m = re.search(rf'^{key}: "([^"]*)"', text, re.M)
    out = set()
    for a, b in re.findall(r"(\d+)(?:\s*[–-]\s*(\d+))?", m[1] if m else ""):
        out |= set(range(int(a), int(b or a) + 1))
    return out


def _counted_links(line, xref=re.compile(TOYOTA_XREF)):
    """Links that stand for printed cross-references: a link whose text is the printed form
    ("[P.53](…)", "[page 12](…)") and the further pages right after it ("[P.53](…), [59](…)").
    Bare page numbers printed without that form (alphabetical index, contents lists) are links
    too, but the printed form cannot be counted against them."""
    n, prev_end, counting = 0, None, False
    for m in re.finditer(r'\[([^\]]*)\]\([^)]*#page-\d+[^)]*\)|<a href="[^"]*#page-\d+"[^>]*>([^<]*)</a>', line):
        label = (m[1] if m[1] is not None else m[2]).strip()
        if xref.fullmatch(label) or xref.match(label):
            counting = True
        elif not (counting and label.isdigit() and re.fullmatch(r",\s*", line[prev_end:m.start()])):
            counting = False
        if counting:
            n += 1
        prev_end = m.end()
    return n


def topic_range(text):
    m = re.search(r"^pages: \[(\d+), (\d+)\]", text, re.M)
    return int(m[1]), int(m[2])


def _printed_lines(manual, doc, root, topics, issues, stats):
    """Every printed line of a built chapter is in its files, and nothing else is.

    Compared as letters and digits only, so wrapping, hyphens and markup do not count. Needs
    chapters that start on a page of their own, and manual.json "body": the height range of the
    text between running header and footer. Pages under "omitted_text" are not compared."""
    from .single import page_refs

    top, bottom, right = (manual["body"] + [10**6])[:3]  # right: where the chapter tab begins
    single = manual.get("reader") == "single-column"
    letters = lambda s: re.sub(r"[\W_]+", "", unicodedata.normalize("NFKC", s))
    chapters = [(p, s) for p in manual["parts"] for s in p["sections"]]
    if single:  # numbered sections, and pages between parts (title pages) that belong to no topic
        chapters = [(p, s | {"page": s["topics"][0]["page"]}) for p, s in chapters]
        for kind in ("front", "back"):
            chapters += [({"slug": f"{kind}-matter"}, {"slug": "", "title": kind, "page": t["page"], "topics": [t]}) for t in manual[kind]]
    for i, (p, s) in enumerate(chapters):
        folder = root / p["slug"] / (s["slug"] or "")
        files = [folder / f'{t["slug"]}.md' for t in s["topics"]]
        if not all(f in topics for f in files) or any(omitted_pages(topics[f]) for f in files):
            continue
        if single:
            last = max(topic_range(topics[f])[1] for f in files)
        else:
            last = chapters[i + 1][1]["page"] - 1 if i + 1 < len(chapters) else manual["last_page"]
        md = ""
        for f in files:
            body = topics[f]
            body = body[re.search(r'^<a id="page-', body, re.M).start(): body.rindex("\n---\n")]
            body = re.sub(r"!\[[^\]]*\]\([^)]*\)|^> \[!\w+\]$", "", body, flags=re.M)
            # (inside an HTML table "[Link key](1)" is text, not a link)
            body = re.sub(r"^(?!\s*<tr>).*$", lambda m: re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", m[0]), body, flags=re.M)
            md += html.unescape(re.sub(r"<[^>]+>", "", body))
        if single:  # a reference wrapped over two lines is two links in the PDF: compare the targets
            printed = sorted({(n, to) for n in range(s["page"], last + 1) for _, to in page_refs(doc[n - 1])})
            printed = sorted({to for _, to in printed})
            starts = {t["sections"][0]["topics"][0]["page"] - 1 for t in manual["parts"]}  # part title pages
            linked = sorted({int(x) for f in files for x in re.findall(r"#page-(\d+)", topics[f])})
            printed = [x for x in printed if x not in starts]
        else:
            printed = sum(len(doc[p - 1].get_links()) for p in range(s["page"], last + 1))
            linked = sum(len(re.findall(r"#page-\d+", topics[f])) for f in files)
        if printed != linked:
            issues["chapter with other links than printed"].append((s["title"], printed, linked))
        partly = set().union(*(omitted_pages(topics[f], "omitted_text") for f in files))
        boxes = md
        md, size, title = letters(md), 0, letters(s["title"])
        heads = defaultdict(list)  # page -> its printed lines
        for page in range(s["page"], last + 1):
            for b in doc[page - 1].get_text("dict")["blocks"]:
                for ln in b.get("lines", []):
                    if not top < ln["bbox"][1] < bottom or ln["bbox"][0] > right:
                        continue
                    line = letters("".join(x["text"] for x in ln["spans"]))
                    if s.get("split") and page == s["page"] and line and title.startswith(line):
                        title = title[len(line):]  # the title of a split chapter heads its README
                        continue
                    size += len(line)
                    heads[page].append(line)
                    stats["printed lines compared"] += 1
                    if line not in md and page not in partly:
                        issues["printed line not in the Markdown"].append((s["title"], page, "".join(x["text"] for x in ln["spans"])))
        if single:
            size += sum(n for p, n in manual.get("picture_letters", {}).items() if s["page"] <= int(p) <= last)
            for t in s["topics"]:  # a title printed only in the running header (alphabetical index)
                size += len(letters(t["title"])) if letters(t["title"])[:12] not in "".join(heads[t["page"]]) else 0
            for label in ("WARNING", "NOTICE", "INFORMATION"):  # a box's head repeated on its next page is left out
                again = sum(1 for p, lines in heads.items() if p > s["page"] and lines[:1] == [label])
                size -= len(label) * min(again, max(0, sum(x.count(label) for x in heads.values()) - boxes.count(f"**{label}**")))
        if size != len(md) and not partly:
            issues["chapter text longer or shorter than printed"].append((s["title"], f"{len(md) - size:+d} characters"))


def run(manual, doc, root):
    """Return (stats, issues): issues maps a check name to a list of findings."""
    root = Path(root)
    issues = defaultdict(list)
    stats = Counter()
    files = sorted(root.rglob("*.md"))
    text = {f: f.read_text() for f in files}
    topics = {f: t for f, t in text.items() if f.name not in ("INDEX.md", "README.md")}
    rel = lambda f: str(f.relative_to(root))
    rng = {}
    for f, t in topics.items():
        m = re.search(r"^pages: \[(\d+), (\d+)\]", t, re.M)
        rng[f] = (int(m[1]), int(m[2]))
    def fragments(t):
        s = set(re.findall(r'<a id="([^"]+)"></a>', t))
        return s | {_heading_id(h) for h in re.findall(r"^>?\s*#{1,6} (.*)$", t, re.M)}

    ids = {f: fragments(t) for f, t in text.items()}
    words_on = {}

    def page_words(p):
        if p not in words_on:
            words_on[p] = doc[p - 1].get_text()
        return words_on[p]

    blank = lambda p: len(page_words(p).split()) <= BLANK_PAGE_WORDS

    # links: target, fragment, label number, page range
    def check_link(f, href, label, is_md):
        if re.match(r"[a-z]+:", href):
            return
        path, _, frag = href.partition("#")
        dest = Path(os.path.normpath(f.parent / path)) if path else f
        if not dest.exists():
            issues["link target missing"].append((rel(f), href))
            return
        stats["links"] += 1
        if not frag:
            return
        if dest.suffix == ".md" and dest not in ids:  # a file of another manual (another edition)
            ids[dest] = fragments(dest.read_text())
        if dest.suffix == ".md" and frag not in ids.get(dest, set()):
            issues["link fragment missing"].append((rel(f), href))
        m = re.fullmatch(r"page-(\d+)", frag)
        if not m:
            return
        stats["page links"] += 1
        page = int(m[1])
        num = re.findall(r"\d+", label or "")
        if label is not None and (not num or int(num[-1]) != page):
            issues["page link label differs from its anchor"].append((rel(f), label, frag))
        if dest in rng and not rng[dest][0] <= page <= rng[dest][1]:
            issues["page link outside the target topic's pages"].append((rel(f), frag, rel(dest), rng[dest]))

    for f, t in text.items():
        for m in MD_LINK.finditer(re.sub(r"^\s*<tr>.*$", "", t, flags=re.M)):
            if not m[1]:
                check_link(f, m[3], m[2] if "#page-" in m[3] else None, True)
        for m in HTML_LINK.finditer(t):
            check_link(f, m[1], m[2] if "#page-" in m[1] else None, False)

    # page anchors: one per page of the topic, in order (a trailing blank page may have one)
    # pages a topic leaves out on purpose (front matter "omitted_pages", docs/conventions.md)
    # have no anchor and still belong to it
    covered = set()
    for f, t in topics.items():
        a, b = rng[f]
        left_out = omitted_pages(t)
        want = [p for p in range(a, b + 1) if p not in left_out]
        seq = [int(x) for x in re.findall(r'<a id="page-(\d+)"></a>', t)]
        extra = seq[len(want):]
        if seq[: len(want)] != want or any(not blank(p) for p in extra) or extra != list(range(b + 1, b + 1 + len(extra))):
            issues["page anchors not one per page in order"].append((rel(f), (a, b), seq))
        covered |= set(seq) | left_out
    # inside a part (or the front or back matter) every page belongs to a topic; pages between
    # parts are part title pages
    for part in manual["parts"] + [{"slug": "front-matter"}, {"slug": "back-matter"}]:
        mine = [r for f, r in rng.items() if rel(f).startswith(part["slug"] + "/")]
        if mine:
            for p in range(min(a for a, _ in mine), max(b for _, b in mine) + 1):
                if p not in covered:
                    issues["page inside a part without a topic"].append(p)
    if rng:
        first, last = min(a for a, _ in rng.values()), max(b for _, b in rng.values())
        stats["pages between parts (title pages)"] = sum(1 for p in range(first, last + 1) if p not in covered)

    # the text after each page anchor is on that page (or the page before: anchors stand
    # before the block in which the page turns)
    norm_page = {}
    for f, t in topics.items():
        lines = t.splitlines()
        for i, ln in enumerate(lines):
            m = ANCHOR_LINE.fullmatch(ln)
            if not m:
                continue
            page, j = int(m[1]), i + 1
            if len(page_words(page).split()) <= (5 if manual.get("reader") == "single-column" else 3):
                continue  # no text layer beyond the page number, running header and chapter tab (certification pages)
            while j < len(lines) and (not lines[j].strip(" >") or ANCHOR_LINE.fullmatch(lines[j])
                                      or re.fullmatch(r">?\s*(!\[.*\)|\[!\w+\]|\*[^*]+, p\. \d+\.\*)\s*", lines[j])):
                j += 1  # also past an editor's note on text left out ("*… in Hebrew only, p. 673.*")
            if j >= len(lines) or lines[j].startswith("---"):
                continue
            snippet = _norm(lines[j])[:25]
            if len(snippet) < 8:
                continue
            stats["anchors checked against the PDF"] += 1
            found = False
            for q in (page, page - 1, page - 2):
                if q >= 1:
                    if q not in norm_page:
                        norm_page[q] = _norm(page_words(q))
                    found = found or snippet in norm_page[q]
            # an item cut by the page turn: only its first words stand at the end of the page before
            found = found or (page > 1 and snippet[:15] in norm_page[page - 1])
            if not found:
                issues["text after a page anchor not on that page"].append((rel(f), page, lines[j][:80]))

    # every printed cross-reference has a link (counted page by page; a difference that the
    # next page makes up is an anchor standing before a block that turns the page). A reference
    # to a page with no content file needs none: the table of contents before the first entry,
    # and entries marked "omit" in manual.json (left out on purpose, e.g. the alphabetical index)
    entries = [t for t in manual.get("front", [])]
    entries += [t for p in manual["parts"] for s in p["sections"] for t in s["topics"]]
    entries += manual.get("back", [])
    unlinkable = set(range(1, entries[0]["page"])) if entries else set()
    for k, t in enumerate(entries):
        if t.get("omit"):
            end = entries[k + 1]["page"] if k + 1 < len(entries) else manual.get("page_count", t["page"]) + 1
            unlinkable |= set(range(t["page"], max(end, t["page"] + 1)))

    def needs_link(x):
        return int(x[1]) not in unlinkable

    # every page reference is a PDF link: those are counted instead of a printed pattern
    exact = manual.get("links") == "pdf"
    xref = re.compile(manual.get("xref", TOYOTA_XREF))
    printed, linked = Counter(), Counter()
    # anchors on consecutive lines: a block running over several pages stands after all of them
    run_of = {}
    for t in topics.values():
        for m in re.finditer(r'(?:^<a id="page-\d+"></a>\n){2,}', t, re.M):
            ps = [int(x) for x in re.findall(r"page-(\d+)", m[0])]
            run_of |= {p: run_of.get(ps[0], ps[0]) for p in ps}
    for f, t in topics.items():
        cur = rng[f][0]
        for ln in t.splitlines():
            m = ANCHOR_LINE.fullmatch(ln)
            if m:
                cur = int(m[1])
                continue
            if exact:
                linked[run_of.get(cur, cur)] += len(re.findall(r"#page-\d+", ln))
                continue
            linked[cur] += _counted_links(ln, xref)
            bare = re.sub(r"\[[^\]]*\]\([^)]*\)|<a [^>]*>[^<]*</a>", "", ln)
            for x in xref.finditer(bare):
                if needs_link(x):
                    issues["printed cross-reference without a link"].append((rel(f), cur, x[0]))
    if rng:
        for p in range(first, last + 1):
            if exact:
                printed[run_of.get(p, p)] += len(doc[p - 1].get_links()) if p in covered else 0
                continue
            for x in xref.finditer(page_words(p)):
                if needs_link(x):
                    printed[p] += 1 + len(re.findall(r"\d+", x[2] or ""))
        carry = 0
        for p in range(first, last + 1):
            if exact:
                break  # compared per chapter (_printed_lines): lists run over several pages
            before, carry = carry, carry + printed[p] - linked[p]
            if carry and before and abs(carry) >= abs(before):
                issues["pages where printed cross-references and links differ"].append(((p - 1, p), carry))
                carry = 0
        if carry:
            issues["pages where printed cross-references and links differ"].append((last, carry))
        stats["printed cross-references"] = sum(printed.values())

    if "body" in manual:
        _printed_lines(manual, doc, root, topics, issues, stats)

    # figures: each file used, under its page's anchor
    used = Counter()
    for f, t in text.items():
        cur = None
        for ln in t.splitlines():
            m = ANCHOR_LINE.fullmatch(ln)
            if m:
                cur = int(m[1])
                continue
            for im in IMG.finditer(ln):
                dest = Path(os.path.normpath(f.parent / im[1]))
                if not dest.exists():
                    issues["figure file missing"].append((rel(f), im[1]))
                used[dest] += 1
                pm = re.search(r"(?:^|/)p(\d+)-\d+", str(dest))
                if pm and (cur is None or not run_of.get(cur, cur) - 1 <= int(pm[1]) <= cur):
                    issues["figure not under its page anchor"].append((rel(f), cur, dest.name))
    for fig in sorted(root.rglob("figures/*.webp")):
        if fig not in used:
            issues["figure file not used"].append(rel(fig))
    stats["figures"] = len(used)

    # INDEX and part README page ranges
    span = lambda a, b: f"p. {a}" if a == b else f"pp. {a}–{b}"
    index = text.get(root / "INDEX.md", "")
    # topics of a chapter split into files are listed in the chapter's README, and the chapter in INDEX
    listed = {}
    for p in manual["parts"]:
        for s in p["sections"]:
            if s.get("split"):
                folder = root / p["slug"] / (s["slug"] or "")
                files = [folder / f'{t["slug"]}.md' for t in s["topics"]]
                if not any(f in rng for f in files):
                    continue
                listed |= {f: folder / "README.md" for f in files}
                a, b = min(rng[f][0] for f in files if f in rng), max(rng[f][1] for f in files if f in rng)
                m = re.search(re.escape(rel(folder / "README.md")) + r"\), (pp?\. [\d–]+)", index)
                if not m or m[1] != span(a, b):
                    issues["chapter missing from INDEX or with other pages"].append((rel(folder), span(a, b)))
    for f in topics:
        if f in listed:
            if f"({f.name})" not in text.get(listed[f], ""):
                issues["topic missing from its chapter's README"].append(rel(f))
            continue
        m = re.search(re.escape(rel(f)) + r"\), (pp?\. [\d–]+)", index)
        if not m:
            issues["topic missing from INDEX"].append(rel(f))
        elif m[1] != span(*rng[f]):
            issues["INDEX page range"].append((rel(f), m[1], span(*rng[f])))
    for f, t in text.items():
        if f.name != "README.md":
            continue
        for m in re.finditer(r"\]\(([^)]+\.md)\), (pp?\. [\d–]+)", t):
            d = Path(os.path.normpath(f.parent / m[1]))
            if d in rng and m[2] != span(*rng[d]):
                issues["README page range"].append((rel(f), m[1], m[2], span(*rng[d])))

    # topics against manual.json (front and back matter entries sit directly in their folder)
    expected = [(root / p["slug"] / (s["slug"] or "") / f'{t["slug"]}.md', t)
                for p in manual["parts"] for s in p["sections"] for t in s["topics"]]
    for kind in ("front", "back"):
        expected += [(root / f"{kind}-matter" / f'{t["slug"]}.md', t) for t in manual.get(kind, [])]
    for f, t in expected:
        if f in rng and rng[f][0] != t["page"]:
            issues["topic start page differs from manual.json"].append((rel(f), rng[f][0], t["page"]))
        if t.get("omit") and f.exists():
            issues["omitted entry has a file"].append(rel(f))
    stats["topics"] = len(topics)
    return stats, issues
