# Content conventions

How a manual is represented in this repository. Fidelity is the governing rule: the Markdown
reproduces the printed manual 1:1 (wording, order, conditions, footnotes). Markdown only
replaces the visual layout; it never rewords, summarises or adds.

These conventions bind every contribution, however it was built (see AGENTS.md). Other
documents than owner's manuals follow them too, with the differences under "Supplements".

## Lists of documents

The table of manuals appears twice, in the same form: in the root `README.md` and in
`manuals/README.md` (links relative to each file). A new manual or edition adds its row to
both.

## Manual folder

```
manuals/<manual-id>/
  manual.json                      title, publication number, issue date, page count
  INDEX.md                         the agent's entry point (see INDEX below)
  1-for-safety-and-security/       part: number + slug of the part title
    README.md                      chapter page: the part's contents (generated, see below)
    1-1-for-safe-use/              section: number + slug of the section title
      seat-belts.md                topic: one file per table-of-contents entry
      figures/                     figures of this section's topics
```

- Front and back matter (the pages before part 1 and after the last part, listed in
  `manual.json` under `"front"` and `"back"`) sit directly in `front-matter/` and
  `back-matter/`, one file per entry (`front-matter/pictorial-index.md`), with their figures in
  that folder's `figures/`. They have no section level and no `README.md`. The back matter,
  the alphabetical index included, is built as topic files like any other.
- An entry marked `"omit": true` in `manual.json` is left out on purpose: it gets no file, its
  pages get no link target, a printed reference to it needs no link, and navigation skips it.
  Printed references to the table of contents (pages before the first entry) have no page to
  link to: they link to `INDEX.md`, which stands in for the table of contents
  (`→[P.2](../INDEX.md)`, p. 10; owner's decision, 2026-12-29). The check does not require
  them.
- One Markdown file per topic listed in the manual's table of contents. A topic that starts
  mid-page begins at its title; the shared page gets a page anchor in both files.
- Part title pages (the part's own contents list) are not content and get no file.
- The chapter page `README.md` lists the part's sections (`## 1-1. For safe use`) with each
  topic's link and pages, and links back to INDEX. Titles and pages only: descriptions and
  keywords live in INDEX. `tools/build.py relink` writes it once every topic of the part is
  built, and links the part's heading in INDEX to it.

### Manuals without section numbers

A manual whose table of contents lists parts and chapters without numbers follows the same tree
with these differences:

```
manuals/<manual-id>/
  2-quick-reference/               part: a running number (folder order only) + slug
    README.md                      the part's chapters
    getting-in.md                  a chapter: one file
  3-controls/
    vehicle-cockpit.md
    opening-and-closing/           a long chapter that divides well: a folder
      README.md                    the chapter's topics
      vehicle-key.md               one file per topic
```

- A chapter is one file by default. A long chapter becomes a folder when its content divides
  into sub-chapters that make sense on their own, following the manual's own headings. Length
  is only a hint to look at it (around 24,000 characters, some 6,000 tokens): when the content
  does not divide naturally, the chapter stays one file, however long.
- `INDEX.md` lists what the table of contents lists: parts and chapters. The topics of a
  chapter split into a folder are listed only in that chapter's `README.md`; its INDEX entry
  links there and carries the keywords of all its topics.
- A part whose only chapter has the part's own title holds that chapter's topics directly.
- Part numbers that are not printed appear in folder names only. Front matter has `part:` and,
  in a split chapter, `section:` with the chapter title.

## Topic file

Order: YAML front matter, top navigation, body, bottom navigation.

```yaml
---
title: Seat belts
part: 1 For safety and security
section: 1-1. For safe use
pages: [33, 36]
---
```

Navigation, top (under the front matter): a breadcrumb, then a table, so the links keep their
place in any viewer.

```
📚 [Index](../../INDEX.md) › [1 For safety and security](../README.md) › [1-1. For safe use](../README.md#1-1-for-safe-use) · pages 33–36

| ⬅️ Previous | Next ➡️ |
|:---|---:|
| [For safe driving](for-safe-driving.md) | [SRS airbags](srs-airbags.md) |
```

Navigation, bottom, after a `---` rule:

```
| ⬅️ Previous | ⬆️ Top | Next ➡️ |
|:---|:---:|---:|
| [For safe driving](for-safe-driving.md) | [Top](#seat-belts) | [SRS airbags](srs-airbags.md) |
```

Front and back matter files use `part: "Front matter"` (or `"Back matter"`), no `section`,
and a breadcrumb without a chapter page: `📚 [Index](../INDEX.md) › Front matter · pages 6–8`.

- Previous/next follow manual order across section and part boundaries: front matter, parts,
  back matter.
- At either end of the manual the missing link is written as `—`.

## Body markup

| Printed element | Markdown |
|---|---|
| Topic title (pink bar) | `# Title` |
| Heading in a grey bar | `## Heading` |
| `■` sub-heading | `### Heading` (symbol dropped) |
| `■` title inside a WARNING/NOTICE box | `#### Heading` |
| Bold lead box under the title | bold paragraph |
| `●` bullet | `- ` list item |
| Grey step numbers `1`, `2` | ordered list |
| `▶ Type A` | bold line `**Type A**` |
| Heading in a white bar with a grey block (multimedia manual, p. 83) | `### Heading`; inside a WARNING/NOTICE/INFORMATION box `#### Heading` |
| "Related Links" at the end of a section | bold line `**Related Links**`, then the links as a list, where printed |
| Bold callout number of a figure legend (`1` Light switch) | list item `- **1** Light switch`, so the number stays as printed |
| Page reference printed as `see page 8` or `Memory function 115` | `see [page 8](…#page-8)`, `[115](…#page-115)` |
| Boxed letter `A` (figure callout, legend) | `` `A` `` |
| Footnote marks `*1`, `*` | kept literally where printed, escaped as `\*1` |
| Cross reference `(→P.162)` | text kept, page linked: `(→[P.162](../../3-…/head-restraints.md#page-162))` |
| Bare page number (`refer to P.50`, contents lists, table cells) | linked the same way: `[P.50](…#page-50)` |
| Legend entry opened by an icon | one paragraph per entry, icon first: `![…](figures/p055-4.webp) Suitable for …` |
| Table with a printed header row | Markdown table; icons stay in their cells as images |
| Table without a header row (label/value tables, p. 510; icon tables, p. 61) | HTML `<table>` with `<td>` cells only, images as `<img>`: a Markdown table always makes its first row a header |
| Table with merged cells | HTML `<table>` with `rowspan`/`colspan`, images as `<img>` |
| Rows faked inside one cell (no rule between them; the lines of one cell pair off with the lines of the next, p. 510 "Quick charge" / "15 A max.") | real rows, one per printed line pair (best effort); an empty cell where a line has no partner |
| Two paragraphs in one table cell | joined with `<br>` |
| Line-end hyphenation | joined (`posi-` + `tion` → `position`); real hyphens kept |
| Printed line break (a line ends early, e.g. after a sentence) | Markdown hard break: `\` at line end |

Page anchors: `<a id="page-34"></a>` on its own line where page 34 begins in that file. They
are kept although some previews (e.g. Zed) show the raw tag: they are the targets of page links
and the agent's source for page numbers in citations (owner's decision, 2026-12-24).
**An anchor always stands outside blocks of content** (owner's decision, 2026-12-25). It never
sits inside a paragraph, a list, a table or a box, where it can break the formatting. When a page
turns inside a block, the anchor goes on its own line right before that block. A word hyphenated
across the turn is joined. The position is approximate on purpose: the block stays whole, and a
link lands at the start of the block where the page begins. Anchors of consecutive pages that
land at the same point stand on consecutive lines. `tools/build.py relink` applies the rule to
every built topic (`tools/kb/anchors.py`), and the lint reports an anchor left inside a block.
Anchor ids are the targets of cross-reference links. Every topic with text on a page holds that
page's anchor, so a page shared by topics has the anchor in each. A link to such a page goes to
the topic that starts there (references point at where a subject begins), unless the words
before the link (its sentence, table cell, or the line above a bare link) name a heading another
topic has on that page: "`D` Clock (→P.109)" opens "Adjusting the clock" at the end of the
gauges topic, not the display topic starting on p. 109. With two topics starting on the page and
no heading named, the later one. `tools/build.py relink` applies this (`tools/kb/linktarget.py`);
a link it gets wrong is fixed by improving that rule, not by hand.

A page link whose target topic is not built yet carries the title `"pending"`:
`[P.159](../../3-…/front-seats.md#page-159 "pending")` (in HTML tables `title="pending"`).
`tools/build.py relink` rewrites every page link and the navigation in place and drops the
mark once the target file and its page anchor exist.

A printed reference to a part's title page (which gets no file) opens that part's `README.md`,
which stands in for it (multimedia manual, p. 17 "→P.179").

Text the manual prints with a typo stays as printed (e.g. "itmay", p. 85).

An icon printed in front of a heading goes inline at the start of the heading, and a
horizontal rule `---` stands before each icon-led entry except right after a `##` heading
(owner's decision, 2026-12-29; troubleshooting, p. 532):
`### ![Figure, page 532](figures/p532-2.webp) The doors cannot be locked or unlocked`.
The icon is no part of the heading's words: it adds nothing to the heading id and is ignored
when relink matches a link to a heading.

Leader-dot lists with callout letters (pictorial index, pp. 11–28) become nested lists: a
bold main entry with its letter, its sub-entries indented under it, the leader dots dropped:
`` - `A` **Side doors** [P.136](…) `` / ``  - Locking/unlocking [P.136](…) ``. A main entry printed
without a letter (a second bold line under the same letter) is a list item without one.

**Exception to 1:1 fidelity** (owner's decision, 2026-12-29): certification and regulatory
pages that repeat the same declaration in several languages keep only the unique English
content. The pages left out are listed in a note at the top of the file and in the front
matter as `omitted_pages: "551–558, 614"`, so `build.py check` expects no anchor for them and
still counts them as the topic's pages. Pages kept but with some text left out keep their
anchors and are listed as `omitted_text: "410–413"`.

## WARNING and NOTICE boxes

```
> [!CAUTION]
> **WARNING**
>
> #### Wearing a seat belt
> - Ensure that all passengers wear a seat belt.
```

- Printed DANGER → `[!CAUTION]`, like WARNING.
- Printed INFORMATION (a framed box, multimedia manual p. 14) → `[!NOTE]`.
- A box whose head is printed again on the next page in mid-sentence is one box: the repeated
  label is left out (multimedia manual, p. 261). The same holds when the page turns in the middle of
  a list, between sub-items of one item (Corolla PZ49X-9AQ47-EN, pp. 73–74), so the sub-items keep
  their level (owner's decision, 2026-12-29). A box that starts a new `■` title or a new main item
  on the next page stays a box of its own.
- Printed WARNING (death or injury) → `[!CAUTION]`; printed NOTICE (damage) → `[!WARNING]`.
- The printed label stays as the first bold line, so the original wording survives.

## Figures

- Format: lossless WebP rendered at 200 dpi, with the smallest palette (16, 32 or 64 colours)
  whose mean error stays within the cap and that keeps small coloured parts (arrows, callouts)
  in colour; full colour only when no palette passes. No SVG.
- Name: `p<page>-<n>` with a 3-digit page and the figure's order on the page, e.g.
  `p034-1.webp`. Append a short description only when the context is certain:
  `p046-1-airbag-manual-on-off-switch.webp`. When in doubt the bare prefix is the name; the
  surrounding text already says what the figure shows.
- Placement: the image sits in the body at the position the figure has in reading order,
  next to the text it illustrates: `![Airbag manual on-off switch](figures/p046-1-….webp)`.
  Alt text follows the same certainty rule; otherwise `Figure, page 46`.
- Small icons count as figures: legend icons, icons in table cells, icons inside a sentence
  (`Press ![Lock](figures/p090-2.webp) twice`).
- Circled numbers (①–④) and the triangle beside WARNING/NOTICE are text, not figures.

## Variants

The manual covers several variants (body type, display size, spare tire vs repair kit,
market). Body text keeps variant conditions exactly as printed. `INDEX.md` marks a topic's
variants in general terms; nothing in the repository refers to a specific vehicle.

## INDEX

`manuals/<manual-id>/INDEX.md` is the agent's orientation point. It opens with the front
matter `title: "Index"` (the website's page title, see "Website"), then the document's `#`
heading. Per topic, in manual order grouped by part and section:

- link to the topic file and its page range;
- one or two sentences on what the topic covers, drawn from the manual;
- keywords: the manual's own terms plus everyday synonyms (e.g. "child seat"
  for "child restraint system"); synonyms appear only in INDEX, never in topic files;
- variants, when the topic is conditional.

When the introduction is long (notes on editions, for example), a link right under the `#` heading
leads to the first `##` heading of the list:
`**[⬇️ Jump to the table of contents](#front-matter)**`, and a
horizontal rule (`---`) separates the introduction from the list.

INDEX is read by people as well as agents, so its text (the introduction, notes on editions,
descriptions) states facts about the document and the vehicle and gives no orders on how to reply.
Write "much of this edition does not apply to such a car", not "do not answer from this edition";
"the version in the car can differ", not "check the version before answering". Directions for
finding something ("open the topic file") are fine, because they serve every reader.

## Supplements

Documents other than an official owner's manual (repair guides, manufacturer service
bulletins, recall notices and the like) live in `supplements/<document-id>/`, never inside a
manual's folder. Everything above applies, with these differences:

- **Id:** make, model, document type and the number printed on the document, lower case with
  hyphens (`toyota-corolla-e21-service-bulletin-t-sb-0123-24`). Without a printed number, use
  the title and the issue date.
- **`document.json`** instead of `manual.json`: title, publisher, document type, number, issue
  date, page count, and the vehicles it applies to as printed (model, years, VIN ranges).
- **Structure** follows the document's own structure: parts and sections when it has them; a
  short document (a bulletin of a few pages) holds its topic files directly in its folder, or
  is a single topic.
- **INDEX** opens with the document's identity (publisher, number, date, vehicles it applies
  to, and the manual edition it amends, if any) before the topic list.
- **Fidelity** is to that document: a bulletin that changes a procedure in the manual is
  reproduced as printed, and the manual's files stay as the manual prints them.


## Website

The repository is published with GitHub Pages (Jekyll, `_config.yml`). A page's browser title
is `<page title> | <title_suffix>`: the page title comes from the front matter `title`, or else
the first `#` heading; the suffix is set per document folder in `_config.yml` under
`defaults` (applied by `_layouts/default.html`, cut to 60 characters). The same suffix is the
heading at the top of each page of that document, linking to its `INDEX.md`.

Every new manual or supplement adds one entry there, with a short readable name of the
document (make, model, document type, number):

```yaml
  - scope:
      path: manuals/<manual-id>
    values:
      title_suffix: "Toyota Corolla HEV HB-TS Owner's Manual (PZ49X-12T06-EN)"
```

Without an entry, its pages fall back to the site title.

Page links written as HTML (`<a href="ecall.md#page-74">`, inside HTML tables) are not
rewritten to the generated pages by Jekyll; in document folders the layout rewrites every
`.md#page-` in a page to `.html#page-`. Keep such links pointing at a topic file, not at a `README.md`.
