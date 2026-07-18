# reviewer2 — Agent Skill

> Ported over from [ChicagoHAI/OpenAIReview](https://github.com/ChicagoHAI/OpenAIReview), developed by [Chao-Chun (Joe) Hsu](https://chaochunhsu.github.io/).

A deep paper-review skill for AI coding agents (Claude Code, Cursor, Codex, and others) — the companion skill to [harrywang/reviewer2](https://github.com/harrywang/reviewer2), the reviewer #2 every paper deserves.

It runs a multi-agent review pipeline — one sub-agent per paper section plus cross-cutting agents (claims-vs-evidence, numerical consistency, fairness of comparisons) — and produces severity-tiered findings (major / moderate / minor) with quotes anchored to the paper text.

## Install

Via [skills.sh](https://www.skills.sh/):

Install into the current project (`.claude/skills/`):

```bash
npx skills add harrywang/reviewer2-skill
```

Or install globally (`~/.claude/skills/`):

```bash
npx skills add harrywang/reviewer2-skill -g
```

## Usage

In Claude Code (or any supported agent):

```
/reviewer2 paper.pdf
/reviewer2 https://arxiv.org/abs/2602.18458
```

Accepts a local file (`.pdf`, `.tex`, `.txt`, `.md`) or an arXiv URL (HTML preferred — best extraction quality). Results are written to `./review_results/`.

## Visualizing results

The skill bundles its own web viewer — no extra packages needed (Python 3 stdlib only). It shows the paper text with review comments anchored inline to the paragraphs they quote, color-coded by severity:

```bash
python3 ~/.claude/skills/reviewer2/scripts/serve.py   # open http://localhost:8080
```

(Use `.claude/skills/reviewer2/scripts/serve.py` for a project-level install.)

The output JSON follows the same viz-compatible contract as the [reviewer2](https://github.com/harrywang/reviewer2) npm package, so results from either can be rendered by the same UI.

## Optional: better PDF parsing

The skill is fully standalone, but if the companion [`openaireview`](https://pypi.org/project/openaireview/) Python package is installed (`pip install openaireview`), the workspace-preparation script automatically uses its higher-quality PDF/HTML parsers (pymupdf4llm, OCR engines) instead of the stdlib-only fallback.

## What's inside

```
skills/reviewer2/
├── SKILL.md                          # the skill definition
├── scripts/
│   ├── prepare_workspace.py          # parse paper, split into sections
│   ├── consolidate_comments.py       # merge + dedupe sub-agent findings
│   ├── save_viz_json.py              # build viz JSON
│   └── serve.py                      # local web server for the viz UI
├── viz/
│   └── index.html                    # visualization UI
└── references/
    ├── criteria.md                   # review criteria given to sub-agents
    └── subagent_templates.md         # sub-agent prompt templates
```

## Related projects

- [harrywang/reviewer2](https://github.com/harrywang/reviewer2) — the Node/TypeScript package: same review pipeline as a headless, JSON-first library for web-app integration (Inngest-ready durable steps, multi-provider LLM support).
- [ChicagoHAI/OpenAIReview](https://github.com/ChicagoHAI/OpenAIReview) — the original Python research project that originated the review pipeline design, prompts, and visualization.

## License

[MIT](LICENSE)
