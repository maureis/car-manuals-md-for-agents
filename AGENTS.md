# Car manuals for agents (in Markdown)

Vehicle documents turned into structured Markdown plus the documents' own figures, so an agent
finds the right passage fast and can show the exact control or part it describes.

The repository is brand-agnostic and not limited to official owner's manuals:

- `manuals/` holds official owner's manuals, one folder per edition.
- `supplements/` holds other documents about a vehicle: repair guides, manufacturer service
  bulletins, recall notices and the like, one folder per document.

The first manual is a Toyota Corolla. Contributions are very welcome: a new manual, another
edition, a supplement, or a fix to an existing one.

## Layout

- `manuals/<manual-id>/`: one folder per manual edition. The id is the make, model and the
  publication number printed on the manual (e.g. `toyota-corolla-hev-hb-ts-pz49x-12t06-en`).
  Holds `manual.json`, `INDEX.md` and the part → section → topic tree.
- `supplements/<document-id>/`: one folder per document, same structure (see
  `docs/conventions.md`, "Supplements").
- `docs/`: the content conventions (binding) and the suggested build workflow.
- `tools/`: optional tooling that built the first manual; `tools/tests/` pins its behaviour.
- `review/`: throwaway review pages, never committed.

## Rules

These apply to every contribution, however it was made:

- Everything in the repository is English: Markdown content, file names, code, comments,
  commits.
- Each folder reproduces one source document 1:1 (wording, order, conditions, footnotes).
  Nothing from another source is mixed in: an owner's manual holds only that manual, and a
  bulletin that amends a manual goes to `supplements/`, not into the manual's files.
- The output follows `docs/conventions.md`: folder and file structure, front matter, page
  anchors, links, figures and INDEX. Agents rely on that structure to find passages.
- Source PDFs stay outside the repository.
- Decisions, conventions and lessons learned go into the repository's docs (`docs/`), not into
  an agent's private memory, so every agent and session shares them.

## Building content (suggested, not required)

How you produce the Markdown is your choice: by hand, with your own scripts, or with the
tooling here. Only the result counts, and it must follow the conventions.

The tooling that built the Corolla manual is there to help:

- `docs/chapter-workflow.md`: a tested workflow for building a manual chapter by chapter with
  a coding agent, including a page-by-page review.
- `tools/build.py`: drafts chapters from a PDF, exports figures, rewrites links, builds review
  pages, and checks a whole manual against its PDF (`build.py check`, useful whatever way the
  content was made). Its reader is tuned to the Toyota layout; another layout needs
  adjustments (see the workflow, "Adding a manual").

Setup: Python 3.14 venv in `.venv/` (`pip install -r requirements.txt`). Run tools as
`./.venv/bin/python -W ignore tools/build.py …` from the repository root and tests as
`./.venv/bin/python -m pytest`. Page tests are pinned to the Corolla edition
PZ49X-12T06-EN: set `MANUAL_PDF` to its path to run them; without it they are skipped
(`MULTIMEDIA_PDF` does the same for the multimedia manual PZ49X-9AQ49-EN). If you change the tooling, keep these tests green.

## Where to start

- **Answering** a question about a vehicle: start at `manuals/<manual-id>/INDEX.md`, and check
  `supplements/` for documents about the same vehicle.
- **Writing or editing** content (Markdown, figures, INDEX): follow `docs/conventions.md`.
- **Building** a manual or a supplement: the suggested route is `docs/chapter-workflow.md`.
