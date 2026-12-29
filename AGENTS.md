# Car manuals for agents (in Markdown)

Owner's manuals turned into chapter-structured Markdown plus the manual's own figures, so an
agent finds the right passage fast and can show the exact control or part it describes.

The repository is brand-agnostic: any vehicle manual can live here, one folder per edition.
The first manual is a Toyota Corolla, and the reader in `tools/kb/` is tuned to that layout
(see `docs/chapter-workflow.md`, "Adding a manual").

## Layout

- `manuals/<manual-id>/`: one folder per manual edition. The id is the make, model and the
  publication number printed on the manual (e.g. `toyota-corolla-hev-hb-ts-pz49x-12t06-en`).
  Holds `manual.json`, `INDEX.md` and the part → section → topic tree.
- `tools/`: extraction tooling shared by every manual; `tools/tests/` pins its behaviour.
- `review/`: throwaway review pages, never committed.

## Rules

- Everything in the repository is English: Markdown content, file names, code, comments,
  commits.
- Content is the manual, reproduced 1:1. Sources other than the manual stay out.
- Source PDFs stay outside the repository; tools take their path as an argument.
- Decisions, conventions and lessons learned go into the repository's docs (`docs/`), not into
  an agent's private memory, so every agent and session shares them.

## Setup

Python 3.14 venv in `.venv/` (`pip install -r requirements.txt`). Run tools as
`./.venv/bin/python -W ignore tools/build.py …` from the repository root and tests as
`./.venv/bin/python -m pytest`. Page tests are pinned to the Corolla edition
PZ49X-12T06-EN: set `MANUAL_PDF` to its path to run them; without it they are skipped.

## Pointers

- **Answering** a question from a manual: start at `manuals/<manual-id>/INDEX.md`.
- **Writing or editing** manual content (Markdown, figures, INDEX): follow
  `docs/conventions.md`.
- **Building** a chapter or adding a new manual: follow `docs/chapter-workflow.md`.
