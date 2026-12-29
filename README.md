# Car manuals for agents (in Markdown)

> [!NOTE]
> Unofficial, community-edited manuals, not published or endorsed by the vehicle manufacturers.
> Each one attempts to reproduce its source PDF 1:1, but mistakes are possible: for safety
> matters, check the original document.

Vehicle documents as structured Markdown with the documents' own figures, built for AI
agents that answer questions about a car and need to show the exact control or part.
Brand-agnostic, and not limited to official owner's manuals:

- `manuals/`: official owner's manuals, one folder per edition;
- `supplements/`: other documents about a vehicle, such as repair guides, manufacturer service
  bulletins and recall notices, one folder per document.

| Brand / model | Body and powertrain | Region | Publication |
|---|---|---|---|
| **BMW** | | | |
| ↳ [4 Series Gran Coupé (G26), after the facelift, 2024+](manuals/bmw-4-series-gran-coupe-01405b8f5c5-en/INDEX.md) | Gran Coupé; petrol (420i, 430i, M440i) and diesel (420d, 430d), 48V mild hybrid | EU/AU | 01405B8F5C5, 2026 |
| ↳ [Navigation, Entertainment, Communication](manuals/bmw-navigation-entertainment-communication-01405b8fdb5-en/INDEX.md) | All models, depending on equipment | Not stated | 01405B8FDB5, 2026 |
| **Toyota** | | | |
| ↳ [Corolla E210 (E21), after the facelift, built from January 2026](manuals/toyota-corolla-hev-hb-ts-pz49x-9aq47-en/INDEX.md) | Hatchback and Touring Sports, hybrid (HEV) | EU | PZ49X-9AQ47-EN, 2026 |
| ↳ [Corolla E210 (E21), after the facelift, built from January 2024 to January 2025](manuals/toyota-corolla-hev-hb-ts-pz49x-12t06-en/INDEX.md) | Hatchback and Touring Sports, hybrid (HEV) | EU | PZ49X-12T06-EN, 2024 |
| ↳ [Corolla HEV HB-TS: Multimedia Owner's Manual](manuals/toyota-corolla-hev-hb-ts-multimedia-pz49x-9aq49-en/INDEX.md) | Hatchback and Touring Sports, hybrid (HEV) | EU | PZ49X-9AQ49-EN, 2026 |

Missing a vehicle? [Request a manual](https://github.com/maureis/car-manuals-md-for-agents/issues/new?template=new-manual.yml).

## Contributing

Contributions are very welcome: a new manual or edition, a supplement, or a fix to existing
content. Whatever you add must follow [docs/conventions.md](docs/conventions.md) (folder
structure, front matter, page anchors, links, figures, INDEX) and reproduce its source
document 1:1, in English. [AGENTS.md](AGENTS.md) sums up the rules and is the entry point for
coding agents.

How you build it is up to you: by hand, with your own tools, or with the tooling in this
repository.

## Suggested tooling

The Corolla manual was built with a coding agent (e.g. Claude Code) that follows AGENTS.md and
the [chapter workflow](docs/chapter-workflow.md): the agent drafts each chapter, checks every
page against the print and flags doubtful cases on a review page for you. This route is
tested; running the tools by hand is possible but less so.

You need the source as a PDF with a text layer; it stays outside the repository.

```sh
python3.14 -m venv .venv && ./.venv/bin/pip install -r requirements.txt
./.venv/bin/python tools/build.py init path/to/manual.pdf <make-model-publication-lang> --toc 2-5 --model "…"
./.venv/bin/python tools/build.py chapter path/to/manual.pdf <manual-id> 1
./.venv/bin/python tools/build.py review path/to/manual.pdf <manual-id> 1   # review/chapter-1/index.html
./.venv/bin/python tools/build.py check path/to/manual.pdf <manual-id>      # links and pages vs the PDF
```

The reader is tuned to the layout of the first manual; a manual with a different layout needs
adjustments in `tools/kb/`, listed in the workflow. `build.py check` verifies links, page
anchors and figures of any manual against its PDF, however the content was made.

## Copyright

The documents' text and illustrations remain the property of their manufacturers and
publishers, who hold all rights to them. This repository is a community effort that makes the
published documents easier to use for owners and their AI assistants; it does not replace
the official documents.
