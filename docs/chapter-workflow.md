# Chapter workflow

A suggested way to build one chapter (manual part) of a manual with a coding agent: it built
the Corolla manual and is the tested route, but not a requirement (see AGENTS.md). Content
rules live in `docs/conventions.md` and bind whatever route you take. A supplement can be
built the same way, scaled down.

You are the **gatekeeper**: the owner reviews only what you flag, so every doubtful case in the
chapter ends up on the review page.

## Adding a manual

1. Pick the id: make, model, publication number, language, lower case with hyphens
   (`toyota-c-hr-…-en`).
2. Run `tools/build.py init <pdf> <manual-id> --toc <first>-<last> --model "…"`, with the
   printed table of contents pages; `--publication`, `--issue` and `--title` override what it
   guesses from the cover. Check `manual.json`: every part, section and topic with its page.
   The tools assume the printed page number equals the PDF page number counted from 1
   (printed page N is `doc[N - 1]` in PyMuPDF), as in the first manual. Check this on a few
   pages; a manual with an offset or unnumbered front pages needs the mapping added first.
   A manual whose PDF bookmarks list every topic needs no printed contents pages:
   `--outline` instead of `--toc` takes the tree from the bookmarks. It also sets
   `"reader": "single-column"`; see "Manuals set in one column" below.
3. Build its first chapter with the steps below and expect to adapt the reader. It is tuned to
   the Toyota layout of the first manual:
   - `tools/kb/toc.py`: TOC entry, section (`1-1.`) and part patterns;
   - `tools/kb/layout.py`: WARNING/NOTICE frame colours, running header, column split;
   - `tools/kb/render.py`: fonts and colours of titles, headings, bullets and step numbers;
   - `tools/kb/figures.py`: header and chapter-tab bands, figure size limits;
   - `tools/kb/glyphs.py`: boxed letters and circled numbers.
   - `manual.json` `"xref"`: how the manual prints a cross-reference, for `build.py check`;
     a regular expression with the page as the first group and further pages (", 136, 140")
     as the optional second, e.g. `"page (\\d{1,4})((?:\\s*,\\s*\\d{1,4})*)"`. Without it the
     Toyota form "→P.200" is assumed. The reader turns references into links with its own
     patterns (`BARE_XREF` and the arrow form in `tools/kb/render.py`): adapt both together.
   - optional `manual.json` settings: `"links": "pdf"` when every page reference is a link in
     the PDF and the Markdown was made with those destinations (`relink` keeps each link's file,
     `check` counts links); `"body": [top, bottom]`, the height range of the text between
     running header and footer, makes `check` compare every printed line with the Markdown (for
     manuals whose chapters start on a page of their own); `"last_page"` for a manual without
     part title pages. Sections without a `num` are chapters without numbers (see conventions).
   Keep the existing manual working: its pinned tests in `tools/tests/` must stay green, and
   a layout difference becomes a setting or a detected case, not a replaced rule. Add pinned
   tests for the new manual's pages the same way.

## Fixing mistakes

Fix a mistake at its source: every artefact the review finds becomes a fix in `tools/kb/`, a
lint rule or test where it can, and a line in this workflow. Hand fixes are for one-off cases
only.

## 1. Draft the topics and export figures

Run `tools/build.py chapter <pdf> <manual-id> <part>` (add `--force` to overwrite). It writes
one Markdown draft per topic with headings, lists, boxes, tables, page anchors,
cross-reference links and figure placements, and exports the figures it places to each
section's `figures/` folder as `p<page>-<n>.webp`. It ends with the lint checks
(`tools/kb/lint.py`: a heading cut in two such as `### When braking (regenerative` +
`**braking)**`, a paragraph starting in lower case) and a relink of the whole manual.
The part ends on the page before the next part's title page; a title page whose contents list
runs over two pages (part 4, pp. 177–178) is recognised by its dot leaders.
Fix every lint finding in the reader, not by hand, and add the case to the lint and the tests
when a new kind of joining mistake shows up. Done when every table-of-contents topic of the
chapter has a draft file and the run reports no unplaced figures and no lint findings.

## 2. Reproduce each page

`tools/build.py show <pdf> <manual-id> <page> [<page> …]` renders each page to
`review/pages/` and prints its Markdown; look at the image and read the Markdown side by side,
two pages at a time. For every page, compare: reading order across columns
and full-width blocks, box boundaries, tables, hyphenation, line breaks, footnotes, figure
positions. Fix systematic errors in `tools/kb/` and rerun step 1; a regenerated draft loses
hand edits, so note one-off fixes (with page numbers) and apply them by hand only after the
last generator run. Record every doubtful case in `review/chapter-<n>/notes.md`, one
`- p<page>: text` bullet each. Done when every page of the chapter has been checked against
its image and the noted hand fixes are applied.

Known blind spots of the reader, found in chapter 1. Look for each of them on every page:

- **Hard line break on a full line.** The page image does not show it, the PDF text does: a line
  that wraps keeps the space after its last word, a line before a printed break has none
  (checked on 10,500 wraps of PZ49X-9AQ47-EN). The reader uses this after a full stop before a
  capital (`Line.ends`, `_hard_break`); other cases (`UN(ECE) R44 approval mark*3` / `The weight
  range…`, a lone `(Part No. …)` line, table cells) are still added by hand, with the same test.
- **Sentence running into the next column or page with a capital letter** (`…weights for an` /
  `UN(ECE) R129…`). Run-ons are joined only before a lower-case word; join by hand.
- **Line breaks inside the bold lead box** under a topic title: not detected, add by hand.
- **Legend item with a second paragraph across a page turn**: becomes a separate paragraph;
  merge it into the item with `\`; relink puts the page anchor before the list.
- **Icon beside several lines of text** (centred on them): the icon lands mid-entry; move it
  to the start of the entry.
- **Tables built only from icons or with illustrations in cells**: the rule-drawn table
  fallback finds most; check the grid, and text drawn as vector art (e.g. `④ *3` that came
  out as a picture) goes back to text.
- **Doubtful glyph flags** (③/④ reads): check each against the image and say so in the notes.
- **Typos in the manual** (`itmay`, p. 85): keep them and note them.
- **Heading under a short right column** (p. 367): a `■` heading in the left column that sits
  below the end of the right column and opens a full-width table is read before the right
  column's text; move that text above the heading by hand.
- **Hard break on a page whose lines are all short** (p. 348, legend entry `B`): the free space
  is measured against the widest line of the column, so when no line reaches the margin a
  printed break is missed; add the `\` by hand.

Handled by the reader since chapter 5 (pinned in `tools/tests/test_layout.py`): paragraphs
inside a table cell are joined with `<br>` (p. 368), and a paragraph
opened by a lower-case brand name (`iPhone`, p. 370) is not a lint finding.

Found in chapter 3:

- **"Failure to do so …" after a lead-in in a WARNING/NOTICE box.** The print starts it on a
  new line on some pages and lets it run on on others, both after a full line. The reader decides
  it by the space at the end of the lead-in line (see chapter 1).
- **Page shared by two topics** (p. 152, 166): relink picks the topic a cross-reference means
  (`docs/conventions.md`, page anchors); check those links in "After the last chapter".
- **Paragraph at the column margin under a numbered or bulleted item** (pink callouts `1`/`2`,
  small print under a bullet): stays a separate paragraph, so the list restarts. Faithful; note it.

Found in chapter 8:

- **Table continued across a page turn without a repeated header** (pp. 504–505, 511–512):
  comes out as two tables. Merge them by hand into one; the page anchor goes before the
  table (relink moves it there). Tables
  that repeat their header row on the new page stay separate, as printed.
- **Rows separated only by cell shading, and one-row tables** (pp. 510, 511): not detected;
  their text comes out as loose lines, partly in the wrong place. Rebuild the table by hand.
- **Rows faked inside one cell** (p. 510: "Charging rates" / "Quick charge" / "Slow charge"
  beside "" / "15 A max." / "5 A max.", without rules between them): the print draws one cell
  where the content is rows. Rebuild them as real rows, one per printed line pair, with an empty
  cell where a line has no partner (see conventions). This is best effort: when the lines do
  not pair off clearly, keep the cell with `<br>` and note it.
- **Table without a printed header row**: the reader tells a header row by its shading across
  the column cells (`_has_header_row` in `tools/kb/layout.py`) and writes a table without one
  as HTML. Check each table against the image: a header row printed without shading, or a
  shaded label column taken for a header, needs a fix in the reader or by hand.
- **False hard break before an unbreakable group** (`replaced with` / `SAE 0W-16`, p. 508):
  the print keeps the group on one line, so the line ends early; remove the `\` by hand.
- **Label line ending a column** (`0W-20 and 5W-30:` with its text at the top of the next
  column, p. 508): becomes its own paragraph; join it with `\` like the same pattern inside
  a column.
- **Line break inside a table cell before a lower-case word** (`Front wheel` /
  `kPa (kgf/cm² …)`, p. 511): read as a wrap; add the `<br>` by hand. Breaks before a
  capital, digit, bracket, bullet or `▶` are found when the word would have fitted.

Found in chapter 2:

- **Space before punctuation in print** (`is on , or`, p. 98): the reader always drops it;
  put it back by hand.
- **Icon legend columns** (warning light lists, pp. 97–99): the reader gives each text line to
  the icon it overlaps most and each caption ("(Red)") to the icon above it. Check every entry,
  especially one icon serving two texts (p. 98) or a wide icon whose text starts further right.
- **Links into a page shared by two topics** (pp. 109, 115, 122, 126): see chapter 3 above.

Found in chapter 6:

- **Icons stacked in one column at the start of step lines** (p. 414: "… and then press" /
  "[OK]." three times): were read as an icon legend, so each icon became its own paragraph and
  the steps broke apart. Handled since chapter 6: a legend entry needs a word beside the icon
  (`_icon_legends` in `tools/kb/layout.py`, pinned in `tools/tests/test_layout.py`).
- **Boxed letter or icon in brackets** ("(A)", p. 419): came out as "( `A`)". Handled since
  chapter 6 (`line_markdown` in `tools/kb/render.py`, pinned). A space printed inside quotes
  ("“ △ ” mark", p. 400) stays.
- **Sentence running over a page turn with an opening bracket** ("… out of the claws" /
  "(B), and remove …", pp. 419–420): not joined (run-ons join only before a lower-case word).
  Join by hand; the page anchor goes before the list item.
- **Pink sub-steps followed by a grey step** (p. 432: step 6, figure, pink `1` `2`, step 7): the
  reader writes both as one ordered list level, and Markdown renumbers "1. 2. 7." as 1–3.
  Nest the figure and the sub-steps under their grey step by hand (indent three spaces). Keep
  their printed numbers 1, 2 (not 6.1, 6.2): the same pink numbers mark the spots in the figure
  (owner's decision, 2026-12-29).
  Pink callout lists that are not followed by a grey step (pp. 345, 358) stay as they are.
- **Hard break before a cross-reference arrow or a number** ("Engine oil selection" /
  "→P.508", "… Refill upper limit mark)" / "1.5 L …", p. 392): the next line does not start
  with a capital, so the break is not seen; add the `\` by hand.
- **False break inside a narrow table cell** ("“Toyota Super" / "Long Life Coolant”", p. 384):
  read as a printed break before a capital; remove the `<br>` by hand.

Found in chapter 7:

- **Step-number font inside a sentence** ("Drive … and then perform step" / bold grey "24" at
  the top of the next column, p. 468): the number opens a line, so it is read as step 24. Join
  it into the sentence by hand.
- **A step going on at the top of the next column with a capital letter** ("Vehicles without
  deck board: …", p. 463; "M20A-FXS engine: Open the hood …", p. 491): becomes a separate
  paragraph, like the chapter 1 run-on. Join it into the step with `\`.
- **Arrow line in a table cell after a line without a full stop** ("SEA (Safe Exit Assist)\*" /
  "→Follow the instructions …", p. 450): no break is found; add the `<br>` by hand.
- **Scanned documents** (declarations of conformity for the jack, pp. 483–484): raster
  pictures; their text exists only in the figure.
- **Two topics starting on one page** (pp. 436, 488): relink picks between them by the words
  before the link, else the later topic.

Handled by the reader since chapter 7 (pinned in `tools/tests/test_layout.py`): the icon cell
of a "Warning light | Details/Actions" table is not taken as the icon's frame, so its caption
("(Red)", p. 444) stays text; a framed icon's outline is not a column rule (p. 449); a table
that `find_tables` runs on into the text below its drawn rules is left to the rule reader
(p. 451); two framed photos joined by a callout line are not a table (p. 491); pieces of one
full-width line split by boxed letters join across the page middle (p. 491); a PDF line that
joins two table cells at different heights is split (p. 478); a bullet item wraps under an icon
that follows its bullet (p. 455); a boxed letter followed only by its full stop joins its
sentence (p. 491); an icon drawn only with rectangles on a white key cap (the "on" bar of a
switch, p. 466) is a figure.

Found in chapter 4:

- Handled by the reader since chapter 4 (pinned in `tools/tests/test_layout.py`):
  - two boxes of the same colour side by side are two boxes (p. 181);
  - a step, bullet or legend entry opened by an icon wraps under the icon, and its lines stay
    in the entry (pp. 201, 204, 213, 225);
  - an icon that opens a line mid-sentence runs on before `.` or `,` as well (p. 213, `[icon].`);
  - "Failure to do so …" after a full stop starts a new line (p. 180);
  - icons drawn only with flat dark bars are figures (p. 228, rear wiper);
  - cells of an icon table are not figure frames, so a caption under the icon stays text (pp. 254,
    255, 260, 279, 280, 284). On a rebuild this also changes p. 61 (chapter 1): icon-only
    crops, `*4` as text, 12 figures instead of 13. The owner kept the committed p. 61 as it is
    (2026-12-29), so a rebuild of chapter 1 must not take over that page;
  - a table header line whose words cross a cell border is split between the cells (p. 254);
  - icons inside a table are not given to an icon legend (p. 265).
- **Boxed sub-headings** (a dark-grey bar inside a frame, between a `##` bar and a `■`
  heading: "Setting the vehicle speed", p. 282): come out as bold paragraphs; keep them.
- **Space before a colon** (`canceled :`, `Starting off :`, pp. 261–272): the general chapter 2
  rule. Search the PDF text of the chapter for a space before punctuation and put each back.
- **URL broken across a page turn** (pp. 232–233): two paragraphs; join them, anchor before.
- **One-row table** (p. 269, "Duplicate display example") and **table continued across a
  column turn** (p. 269): as chapter 8, rebuild or merge by hand.
- **Item number hyphenated at a line end** (`ZWE219R-DWX-` / `PBW`, p. 216): the hyphen is
  kept; check the code printed elsewhere (p. 217 `DWXPBW`) and drop it.
- **Short lines in a column of footnoted values** (`*1` line ends, pp. 189–190): the
  short-column blind spot; add the `\` by hand.
- **Line under a short right column, before a full-width table** (p. 300, "The distance and
  buzzer"): the chapter 5 blind spot again; move the heading by hand.

Then give descriptive names where the context is certain:
`tools/build.py rename <manual-id> p046-1 "airbag manual on-off system components" --alt "…"`
renames the file and updates the Markdown. Pin the fixed behaviour with a regression test in
`tools/tests/` for every generator fix that came from a page.

## 3. Write INDEX entries

Add the chapter's topics to `INDEX.md` (see conventions). Done when every topic file of the
chapter has an entry.

## 4. Build the review page

Run `tools/build.py review <pdf> <manual-id> <part>`. It writes `review/chapter-<n>/index.html`:
a **To check** list at the top (your notes, then the reader's automatic flags), then every page
with its figure boxes, the figures under their final names and the page's Markdown. Your notes
flag at least:

- figures without a frame, and crops that look clipped or include stray text;
- pages where the figure count or placement is doubtful (e.g. a picture drawn only with
  straight lines, which detection skips);
- icons in tables and legends, and any icon left out;
- tables and layouts that did not map cleanly onto Markdown;
- text you could not reproduce 1:1, with the reason.

Done when every flagged case, automatic flags included, carries its reason and what you did
about it. Report a summary in the chat and wait for the owner's verdict.

## 5. Clean up

After the owner approves: delete `review/chapter-<n>/` and `review/pages/`, and commit the
chapter on `main`.

## After the last chapter

Run `tools/build.py relink <pdf> <manual-id>` and resolve what it still reports as pending:
`grep -rn 'pending' manuals/<manual-id>` lists each link. Then check every link into a page
shared by topics: list each with the words before it and the topic it opens, and confirm the
topic is the one meant. Where relink chose wrong, improve the rule in `tools/kb/linktarget.py`
(pin the case in `tools/tests/test_linktarget.py`) and relink again; a hand fix is undone by
the next run. Corolla: 140 such links on 40 pages; the topic-at-the-top rule got 109 wrong.
Done when no link is pending and every page link opens the right topic.

Finally run `tools/build.py check <pdf> <manual-id>` (`tools/kb/check.py`). It checks the whole
manual against the PDF and exits 1 on any finding: link targets and fragments, page link labels
against their anchors and the target topic's pages, one page anchor per page in order, the text
after each page anchor on that PDF page, every printed cross-reference linked, every figure
file used under its page's anchor, INDEX and README page ranges, and topic start pages against
`manual.json`. Done when it reports no findings. (Run before the last chapter, it reports the
links to unbuilt topics as missing targets.)

## Manuals set in one column

The Corolla multimedia manual (PZ49X-9AQ49-EN) has a layout of its own: one column, framed
figures at the side, every topic on a page of its own, every page reference a link in the PDF.
`"reader": "single-column"` in `manual.json` selects `tools/kb/single.py`; its docstring lists what
it relies on. Differences from the steps above:

- **Descriptions of pictures.** The same icon is printed dozens of times. `chapter --names <json>`
  takes descriptions by figure (`"p017-1"`) or by image digest (every copy of an icon at once),
  and names the files with them. The run lists the pictures without a description by digest. A
  description of a boxed letter printed as a picture is the letter itself (`` "`B`" ``): it becomes
  text. Count those letters per page in `manual.json` `"picture_letters"`, so `check` can compare
  the length of the text.
- **The same picture is not always the same meaning.** On p. 128 one image stands for "show" and
  "hide" the main menu, and only its orientation on the page differs. A name by figure wins over
  a name by digest: check icon pairs against the page.
- **Fast rebuilds.** `chapter --no-relink` skips the relink, so the parts can be drafted in
  parallel (they write to different folders) and relinked once at the end.
- **Hand-written parts** (certification scans, text printed as a picture, the pictorial index)
  belong in a script that is run after each rebuild, not in the drafts.
- **Marks cut from a scanned page** are rendered from the page itself: `export_webp` isolates the
  figure and drops a picture that is larger than the crop.
- **`check` compares every printed line** (`"body"`) and the length of each section. It found
  lost and doubled text that the page review had missed; run it after every reader fix.

## Building several chapters in parallel

The owner may have several chapters built at once, one subagent per part. Lessons from the
first round (parts 2, 3, 5 and 8):

- **One git worktree per agent.** `build.py chapter` relinks the whole manual and reader fixes
  go into the shared `tools/kb/`, so agents in one checkout overwrite each other. The venv lives
  only in the main checkout: an agent runs its interpreter by absolute path.
- **One scratch folder per agent.** Agents in one session share its scratchpad. Each keeps its
  helper scripts in its own subfolder (`scratchpad/part-<n>/`); a generic name such as
  `rebuild.sh` gets overwritten by another agent and run against the wrong worktree.
- **Agents stop after step 4** and commit on their worktree branch only; nothing reaches
  `main` before the owner's review.
- **Expect the same reader problem to be fixed twice, differently.** Round 1 got two fixes each
  for wrapped titles, switch icons on white key caps, line breaks in table cells, part title
  pages and page anchors. At merge, keep one version of each fix and all pinned tests.
  Then rebuild every part of the round in a scratch copy with the merged tools and compare
  with the committed drafts: the figures must match exactly, and the text may differ only by
  the hand fixes. Parts built in earlier rounds are compared differently: rebuild them with
  the tools of `main` and with the merged tools, and compare those two builds, since their
  committed figures may come from an older reader (round 2: key-cap icons in parts 1, 3, 5
  and 8 are cropped tighter than any current build).
- **A reader fix from one part reaches pages of the others.** Round 2: "Failure to do so"
  after a full stop starts a new line (from p. 180) also split the lines in parts 1, 3 and 5,
  where most were already split by hand; the rest were made to match. Look at every change
  outside the agent's own part in that comparison.
- **One review file for the round, mid and high priority only** (owner's decision,
  2026-12-29). Agents rate every note: high (content possibly wrong or lost, or a decision
  that changes conventions or many files), mid (an owner decision on an ambiguous rendering,
  or a visual check the agent is unsure of), low (handled routinely, cosmetic). The review file
  holds the high and mid items, each with a recommendation; low items stay in the agents'
  notes. The owner then resolves them one by one.

Found in the second edition of the Corolla manual (PZ49X-9AQ47-EN):

- **Small coloured parts of a figure turned grey** (pink arrows, p. 323): the smallest palette
  met the mean error although the arrow was gone, in 210 of 1,369 figures. `webp_bytes` now also
  checks that coloured pixels keep their colour. Figures of the manuals made before were not
  exported again.
- **Warning light icon drawn only with rectangles** (battery, pp. 101, 463): was missing. Its dark
  ground now counts as a drawing (`LAMP` in `tools/kb/figures.py`).
- **Link to a topic that only ends on the page** because of one general word ("engine", p. 511):
  such a topic now needs half of its heading, or half of the context, in common.
- **An icon opening a line** ("… the switch automat-" / "ically returns to [icon]", pp. 217-219)
  splits the sentence into paragraphs; join by hand.
- **Header row cut in two, or two rows read as one** in small ruled tables (pp. 283, 465, 540):
  rebuild by hand.

## A new edition of a manual that is already here

- Find every edition in between before naming the cars an edition covers. Toyota's catalogue
  (<https://www.toyota.co.uk/customer/manuals>) lists each edition with its line-off date, which is
  the "L/O" date on the cover. The newest edition's date is not the date its content came in.
- An edition that differs only in a few points from one already here does not get its own folder. The
  INDEX of the edition that is here names it (publication number, line-off date, where to find it)
  and lists the differences, and the tables of manuals give the earlier starting date.
- Compare the two PDFs first (word diff by topic title; section numbers may have shifted). The old
  edition stays; the new one gets its own folder.
- Draft the new edition from its own PDF. The hand corrections of the old edition can be carried
  over by a three-way merge: base = the reader's draft of the old PDF, theirs = the approved old
  file, ours = the draft of the new PDF. Take a correction only where the text around it is the
  same, and list the rest for the page check. Do not merge `<br>` changes in tables this way:
  rows get moved or lost.
- Match figures by picture to carry over their descriptive names.
- The page-by-page check is still needed in full: values, units and conditions change silently.
- Several agents can check page ranges at the same time when each edits only its own topic files
  and figures, writes its INDEX entries and doubtful cases to `review/`, and leaves links, tools
  and commits to one main session.

## Front and back matter

`tools/build.py chapter <pdf> <manual-id> front` (or `back`) drafts the front or back matter
like a part: front from its first entry to the page before part 1's title page, back from its
first entry to the last page (or the page before an entry marked `"omit"`). `review` takes
`front`/`back` too. Lessons from the Corolla front matter (pp. 6–28):

- **Leader-dot lists are not read by the page reader.** The pictorial index (pp. 11–28) came
  out as broken paragraphs and HTML tables with empty cells. It was generated by a one-off
  script from the PDF text: lines with leader dots, bold main entries, boxed callout letters
  (`kb.glyphs.find_boxed_letters`, matched to the text line at the same height, list column
  only), section headings, footnotes and the figures of `layout.read_page`, then checked line
  by line against the PDF text (every printed line present). Teach the reader this layout
  before another manual needs it.
- **A table row's white fill read as a figure** (p. 9, WARNING row): the figure covered the
  whole row and the row came out empty. The icon was exported by hand from its own rectangle.
- **Link targets on shared pages** (kb/linktarget.py): a reference closing an item after its
  last sentence ("… immediately. (→P.488)") reads the whole item; a line after a hard break
  (`\`) continues the paragraph above ("**Light bulbs …**\" + "(Replacing method: P.429)");
  equal heading scores are decided by the words all of a topic's headings on the page share
  with the context. Each change was checked by relinking the whole manual and diffing: no
  existing target moved.
- **Alphabetical index sub-entries** (kb/linktarget.py, `choose(..., parent)`): an indented
  entry goes to the topic whose whole title its parent entry names, when that topic starts on
  the page ("Light bulbs" › "Replacing 429"). Mixing the parent's words into the context was
  tried and rejected: group entries ("Emergency, in case of", "Multi-information display")
  outvoted the sub-entry's own words and moved correct links.
- **Bare page numbers** (alphabetical index "132, 134") are not printed cross-references:
  `check` counts only links whose text is the printed form ("P.53") and the pages listed right
  after one, when comparing references and links page by page. Pages with no text layer beyond
  the page number and running header (certifications) are not compared with the Markdown.
- Lists that run on across a page turn are one block, so the page anchor stands before the
  list (docs/conventions.md); `check` accepts the shifted cross-reference count because the
  next page makes it up.
