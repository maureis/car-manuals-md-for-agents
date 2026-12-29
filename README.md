# Car manuals for agents (in Markdown)

Vehicle owner's manuals as chapter-structured Markdown with the manual's own figures (WebP),
built for AI agents that answer questions about a car and need to show the exact control or
part. Brand-agnostic: one folder per manual edition under `manuals/`.

| Manual | Status |
|---|---|
| [Toyota Corolla HEV HB-TS, PZ49X-12T06-EN](manuals/toyota-corolla-hev-hb-ts-pz49x-12t06-en/INDEX.md) | chapter 1 of 8 |

## Add a manual

Build a new manual together with a coding agent (e.g. Claude Code) that follows
[AGENTS.md](AGENTS.md) and the chapter workflow: the agent drafts each chapter, checks every
page against the print and flags doubtful cases on a review page for you. This is the only
flow that has been verified so far; running the tools by hand is possible but untested.

You need the manual as a PDF with a text layer; it stays outside the repository. The tools
the agent runs:

```sh
python3.14 -m venv .venv && ./.venv/bin/pip install -r requirements.txt
./.venv/bin/python tools/build.py init path/to/manual.pdf <make-model-publication-lang> --toc 2-5 --model "…"
./.venv/bin/python tools/build.py chapter path/to/manual.pdf <manual-id> 1
./.venv/bin/python tools/build.py review path/to/manual.pdf <manual-id> 1   # review/chapter-1/index.html
```

The reader is tuned to the layout of the first manual; a manual with a different layout needs
adjustments in `tools/kb/`. [docs/chapter-workflow.md](docs/chapter-workflow.md) lists where,
and the full build and review steps; [docs/conventions.md](docs/conventions.md) defines the
output format. [AGENTS.md](AGENTS.md) is the entry point for coding agents.

## Copyright

The manuals' text and illustrations remain the property of their manufacturers, who hold all
rights to them. This repository is a community effort that makes the published manuals
easier to use for owners and their AI assistants; it does not replace the official manual.
