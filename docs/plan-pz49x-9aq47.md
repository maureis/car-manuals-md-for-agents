# Plan and TODO: Toyota Corolla HEV HB-TS, PZ49X-9AQ47-EN

Working file for one build; delete it when every box is ticked. Rules: `docs/conventions.md`;
page checks: `docs/chapter-workflow.md`, step 2.

- New edition: `manuals/toyota-corolla-hev-hb-ts-pz49x-9aq47-en/`, L/O 1/10/2026, 680 pages, TSS software Ver. 3.
- Old edition: `manuals/toyota-corolla-hev-hb-ts-pz49x-12t06-en/`, L/O 08/01/2024, 648 pages, Ver. 2.
- About 95 % of the words are the same. Comparison: `review/edition-diff/` (local, not committed).

## Before iteration 1 (main session)

- [x] `build.py init`; labels "built from January 2024" and the Ver. 2 note in the old INDEX
- [x] `manual.json`: add the back matter the contents pages do not list (certifications, gas station information)
- [x] Draft all parts centrally with `build.py chapter`
- [x] Carry over the hand corrections and figure names of the old edition where text and figure are
      the same (three-way merge: old draft, old final, new draft; 197 of 257 corrections); the rest is in
      `review/packages/<letter>.md`. Front and back matter are not drafted yet (package O)

## Packages (one subagent each)

| Iteration | Package | Pages | Content |
|---|---|---|---|
| 1 | A | 32–71 | 1-1, 1-2 |
| 1 | B | 72–98 | 1-3, 1-4, 1-5 |
| 1 | C | 100–134 | part 2 |
| 1 | D | 136–180 | part 3 |
| 1 | E | 183–216 | 4-1, 4-2 |
| 2 | F | 217–258 | 4-3, 4-4, 4-5 up to PCS |
| 2 | G | 259–303 | 4-5, LTA to BSM |
| 2 | H | 304–344 | 4-5 from the parking assist-sensor, 4-6 |
| 2 | I | 346–382 | part 5 |
| 2 | J | 384–418 | 6-1, 6-2, 6-3, 6-4 up to the 12-volt battery |
| 3 | K | 419–452 | 6-4 from Tires |
| 3 | L | 454–487 | 7-1, 7-2 up to the puncture repair kit |
| 3 | M | 488–516 | 7-2 from the spare tire |
| 3 | N | 518–546 | part 8 (customization tables: check every value by eye) |
| 3 | O | 6–30, 548–680 | front and back matter |

## Rules for the subagents

- Edit only the topic files and figures of your own package. Scratch files: `scratchpad/package-<letter>/`.
- Compare every page with its image; content comes from the new PDF only.
- Do not edit `tools/`, `INDEX.md`, READMEs, `manual.json` or another package's files. Do not run
  `chapter`, `relink` or `check`, and do not commit.
- Leave links to other files alone, even wrong ones.
- Hand back: INDEX entries for your topics, doubtful cases with page numbers (high / mid / low),
  reader faults, wrong links you noticed.

## After each iteration (main session)

- [x] Iteration 1: packages A-E checked page by page, INDEX entries and notes in `review/packages/`
- [x] Iteration 2: packages F-J the same; printed line breaks of pp. 30-546 corrected from the PDF text
- [ ] Iteration 3: the same

## At the end: do not forget

- [ ] **Links between pages and files:** `build.py relink`, no `pending` left, check links into pages
      shared by topics, then `build.py check` without findings
      Known wrong targets on shared pages (fix the rule in `tools/kb/linktarget.py`): P.299 on p. 102
      opens the speed limiter, should open BSM; P.511 on pp. 106, 112, 196 and in "If a warning message
      is displayed" opens "If the 12-volt battery is discharged", should open "If your vehicle overheats"
- [ ] Old edition, `pcs-pre-collision-system.md` p. 244: join the WARNING box across the page turn (new rule)
- [ ] Reader: icons drawn only with rectangles are missed (battery icon, pp. 101, 463)
- [ ] Exporter (`webp_bytes`): the small palette drops small coloured parts (pink arrow, p323-1, p324-1, p324-2, faintly
      p332-1, p390-1). Fix, then find and re-export every figure of the new edition that lost colour
- [ ] Reader: use the space at the end of a PDF text line (wrap) or its absence (printed break) instead of the free width; test;
      write it into `docs/chapter-workflow.md`. The old edition was not checked this way
- [ ] **Old INDEX, Ver. 3 pointer:** next to the Ver. 2 note, link to the exact place in the new edition
      for cars updated to Ver. 3: "Toyota Safety Sense software update" (p. 237) and section 4-5
      (pp. 237–338). Say that the new edition also describes hardware an older car may lack
      (driver monitor camera, p. 247)
- [ ] New INDEX: L/O date and its reading, TSS Ver. 3 note, link back to the old edition
- [ ] Multimedia manual PZ49X-9AQ49-EN: link both INDEX files; review the old INDEX's link to it
- [ ] Rows in `README.md` and `manuals/README.md` ("built from October 2026"); `_config.yml` entry
- [ ] Lessons into `docs/chapter-workflow.md`; delete this file and `review/edition-diff/`

## State (2026-12-29), for picking the work up again

- Branch `corolla-pz49x-9aq47`; one commit per iteration, no push, `main` only after the owner approves the whole.
- Owner's go: iterations 2 and 3 run without a stop between them. Iteration 1 is done and committed.
- Iteration 2 is done and committed. Iteration 3 (K-O) was started right after; each agent hands back a report and
  leaves `review/packages/<letter>-index.md` and `-notes.md`. A package without these two files is not finished.
- Then: check that only the packages' own files changed (`git status`), lint
  (`review/lint.py <manual-id> 419 546`), spot-check pages against the image, commit, do the list above.
- Every agent gets `review/packages/BRIEF.md`, its worksheet `review/packages/<letter>.md` and a scratch
  folder of its own; name the difficult pages of its package in the prompt.
- Package O: raw drafts come from `build.py chapter … front|back --no-relink` (logs in `review/draft-logs/`).
  The pictorial index needs a script (see `docs/chapter-workflow.md`, "Front and back matter");
  certifications keep only the English text, with `omitted_pages`, as in the old edition.
