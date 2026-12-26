# AGENTS.md

Project entry point for AI agents in this repository.

**You MUST read [`skills/ppt-master/SKILL.md`](skills/ppt-master/SKILL.md) before any PPT task or repo modification.** It owns global execution discipline and points to [`skills/ppt-master/workflows/routing.md`](skills/ppt-master/workflows/routing.md) for Generate PPTX profile selection. The selected runtime owns its steps, gates, and commands.

**Repository execution anchor**: resolve the absolute repository root from this file's path and retain the absolute `skills/ppt-master` root before the first command. Paths here are repository-relative notation only; expand them through those absolute roots, retain the absolute project path returned by initialization, and never `cd skills/ppt-master` or `cd projects/...`. Keep stderr separate when parsing machine-readable stdout (never `2>&1` upstream of a JSON/XML parser). Invoke each tool once per concrete argument set; never encode flags in scalar shell strings, batch through a shell loop, or add a downstream parser when the tool prints a compact summary.

## Project Overview

PPT Master turns source material into new, natively editable DrawingML PPTX.

- **Generate PPTX**: [Quick Mode](skills/ppt-master/workflows/profiles/quick-generate.md) (default, one-pass authoring, auto-derived themes) or [Guided Mode](skills/ppt-master/workflows/generate-pptx.md) (opt-in, two-stage confirmation, deterministic `compile-lock`). Both verify a draft before publishing. [Beautify](skills/ppt-master/workflows/profiles/beautify-pptx.md) rebuilds a deck with frozen text, count, and order. [Image to PPTX](skills/ppt-master/workflows/profiles/image-to-pptx.md) reconstructs raster pages in Quick Mode on a vision host. [Explicit OCR mode](skills/ppt-master/workflows/profiles/ocr-generate.md) uses a separate local `jchocr` runtime.
- **Existing decks and templates**: apply existing compatible template workspaces or inspect raw PPTXs as one-off references. See [`routing.md`](skills/ppt-master/workflows/routing.md) for supported source uses and output boundaries.
- **Core authoring references**: compact [`executor-base.md`](skills/ppt-master/references/executor-base.md), preset-shape/chart/table vocabularies, [`icons/README.md`](skills/ppt-master/templates/icons/README.md), and `svg_slide.py describe` before P01 in Quick and Guided Mode. [`shared-standards-core.md`](skills/ppt-master/references/shared-standards-core.md), structured-template and notes references, [`canvas-formats.md`](skills/ppt-master/references/canvas-formats.md), and standalone CLI docs load on demand.

## Required Conventions

- **Style rules**: follow [`docs/rules/`](docs/rules/) when editing prompts under `skills/ppt-master/references/`, Python under `skills/ppt-master/scripts/`, or prose.
- **Prompt layers & ownership**: follow [`docs/rules/prompt-layers.md`](docs/rules/prompt-layers.md) and [`docs/rules/ownership.md`](docs/rules/ownership.md) (one owner per cross-file rule in [`docs/rules/rule-owners.md`](docs/rules/rule-owners.md); craft and minimal authoring contract in prompts, enforced grammar and importer behavior in [`scripts/docs/`](skills/ppt-master/scripts/docs/)).
- **Markdown language**: follow [`docs/rules/language.md`](docs/rules/language.md) — one language per file matching its siblings; non-English text in an English file only as quoted content (trigger text, sample values, rendered labels, proper nouns), never as rule wording. Never hard-code chat reply language.

## Compatibility Boundary

- This repository is a workflow/skill package, not an app scaffold. Do not create `.worktrees/`, CI, or mandatory branches unless requested. Tests live only in `skills/ppt-master/scripts/tests/` ([`docs/rules/code-style.md`](docs/rules/code-style.md) §11).
- On conflict with a generic coding skill, [`skills/ppt-master/SKILL.md`](skills/ppt-master/SKILL.md) wins inside this repository.
