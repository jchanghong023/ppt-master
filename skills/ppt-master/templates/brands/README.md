# Brand Identity Presets

**Brand-only templates**: identity bundles (color / typography / logo / voice / icon style) without an SVG roster. Strategist locks the identity segment as truth; Executor composes pages freely under it. Brand is one of four kinds alongside [`styles/`](../styles/), [`layouts/`](../layouts/), and [`decks/`](../decks/); the shared kind and workspace model lives in the parent [`README.md`](../README.md).

## How brands are consumed

Selection and installation follow [`routing.md`](../../workflows/routing.md) §5 and [`apply-template-workspace`](../../workflows/stages/apply-template-workspace.md). This file owns only the Brand schema.

## Workspace contract

```text
<brand_workspace>/
├── templates/design_spec.md   # required — identity spec with YAML frontmatter `kind: brand`
├── images/                    # optional — logo.<ext>, alternate lockups, visual assets
├── icons/                     # optional — branded icon overrides
└── exports/                   # normally absent; Git-ignored derived artifacts only
```

Logo filenames are descriptive; `design_spec.md` §IV lists the exact `../images/...` paths and usage. `I. Brand Overview` plus at least one locked identity section (`II. Color Scheme`, `III. Typography`, `IV. Logo`, `V. Voice & Tone`, `VI. Icon Style`) are required; omit any section intentionally left unrestricted downstream (and omit `primary_color` only when `II. Color Scheme` is omitted) and omit empty optional directories.

## Discovery index

The built-in [`brands_index.json`](./brands_index.json) maps `brand_id → { summary, primary_color }`. The optional local index uses the same fields.
