# Layout Templates

**Layout = a structure-only reusable template bundle**: canvas, Master/Layout structure, page types, slot geometry, semantic text roles, alignment/wrapping/capacity behavior, and the SVG roster — no brand color, typeface/weight identity, final type scale, logo, voice, or icon style (those come from a Brand/Deck or the confirmation stage). A layout may describe the content shapes and delivery conditions its geometry supports but never owns a communication objective, audience outcome, narrative sequence, boilerplate, or example content downstream must preserve — a structurally useful "board update" page stays a Layout; a board-update sequence with required decision, risk, and action roles is a Deck. Neutral colors, safe fonts, and provisional sizes in prototypes are preview values, not identity or a locked scale; Strategist inspects the prototypes and content, decides how much structure to reuse, and writes the exporter plan automatically. The shared kind and workspace model lives in the parent [`README.md`](../README.md).

| Axis | Layout behavior |
|---|---|
| Template kind | `layout`: structure only |
| Workspace provenance | Existing `replication_mode` metadata; `mirror` permits literal reuse under the same brand-neutral and application-neutral boundary |
| Application planning | Guided Mode Strategist or Quick Mode context decides literal, structural, or style-only use and any strict/adaptive value |
| PPTX structure | The workspace is `structured`. Generated PPTX is structured unless the user requests visual-only application |

The tracked built-in [`layouts_index.json`](./layouts_index.json) maps `layout_id → { summary, canvas_format, page_count, page_types }`; this README defines the kind and enumerates no layouts.

## Selection and identity boundary

Selection and installation follow [`routing.md`](../../workflows/routing.md) §5 and [`apply-template-workspace`](../../workflows/stages/apply-template-workspace.md).

## `design_spec.md` contract

Portable structural metadata plus rules unique to this layout; no Template Overview, application contract, or identity section — the frontmatter `summary` carries selection context.

```markdown
---
layout_id: <slug>
kind: layout
category: general | scenario | government | special
summary: <one-line structural use case>
canvas_format: ppt169
canvas_width: 1280
canvas_height: 720
canvas_viewbox: "0 0 1280 720"
replication_mode: standard | fidelity | mirror
native_structure_mode: structured
page_count: <N>
page_types: [cover, toc, chapter, content, ending]
---

# [Layout Name] — Design Specification

## IV. Signature Design Elements
## V. Page Roster
## VII. Placeholder Overrides      # omit when none
```

`replication_mode` records how the workspace was produced. `Signature Design Elements` describes only reusable structure (grids, zones, image behavior, density rhythm, text roles, alignment/wrapping/capacity, slot conventions) and introduces no palette, typeface identity, type scale, objective, or narrative sequence; `Page Roster` lists every SVG with Layout key, picker name, content shape, and slot behavior.

## Structured SVG and slot contract

Every SVG is a complete Slide prototype under [`pptx-structure-interface.md`](../../references/pptx-structure-interface.md) §2. A `picture` slot declares a frame, not the final image. A `chart` or `table` slot requires the corresponding native marker and `--native-charts-and-tables` on export. `{{PLACEHOLDER}}` strings are prototype copy; the native binding comes from `data-pptx-placeholder`. A `placeholders:` frontmatter map may document per-prototype token overrides. For the legacy boundary see §3 of the same interface.

For workspace paths and optional assets, see the parent [`README.md`](../README.md). A Style can supply direction and method alongside a Layout's structure.
