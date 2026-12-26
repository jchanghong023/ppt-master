# Deck Templates

**Deck = a reusable solution for a recurring presentation family**: descriptive application context (which situations it serves, which outcomes it supports, which narrative/page roles commonly appear) together with presentation identity and reusable structure. It describes the resource without deciding which pages or content a future presentation must keep. `kind: deck` does not imply literal mirror reuse. The shared kind and workspace model lives in the parent [`README.md`](../README.md).

| Axis | Deck behavior |
|---|---|
| Template kind | `deck`: application context + integrated identity + structure |
| Workspace provenance | Existing `replication_mode` metadata; `mirror` permits literal reuse but does not select it |
| Application planning | Guided Mode Strategist or Quick Mode context decides which prototypes to select, repeat, skip, or reorganize and derives the exporter behavior |
| PPTX structure | The workspace is `structured`. Generated PPTX is structured unless the user requests visual-only application |

The tracked built-in [`decks_index.json`](./decks_index.json) maps `deck_id → { summary, canvas_format, page_count, primary_color }`; this README enumerates no decks. Index summaries lead with the presentation family and outcome — visual tone alone never selects a Deck; open its Template Overview to judge fit.

## Selection and installation

Selection and installation follow [`routing.md`](../../workflows/routing.md) §5 and [`apply-template-workspace`](../../workflows/stages/apply-template-workspace.md).

## `design_spec.md` contract

Portable metadata plus package-owned application, identity, and structure rules, not generic authoring guidance.

```markdown
---
deck_id: <slug>
kind: deck
category: brand | general | scenario | government | special
summary: <one-line recurring presentation family and intended outcome>
primary_color: "#XXXXXX"
canvas_format: ppt169
canvas_width: 1280
canvas_height: 720
canvas_viewbox: "0 0 1280 720"
replication_mode: standard | fidelity | mirror
native_structure_mode: structured
page_count: <N>
---

# [Template Name] — Design Specification

## I. Template Overview
## II. Color Scheme
## III. Typography                 # omit only when the shared default is used
## IV. Signature Design Elements
## V. Page Roster
## VI. Assets                      # omit when none
## VII. Placeholder Overrides      # omit when none
```

`replication_mode` records how the workspace was produced. `Template Overview` is descriptive application context — family, intended audiences/outcomes, delivery/reading assumptions, representative roles — broad when the source supports related uses yet specific enough to help Strategist understand the resource. `Page Roster` lists every SVG with its Master/Layout identity, role, visual character, reusable slots, and capacity, never marking pages required/optional/repeatable or content fixed/replaceable/example-only. Every additional authored Master is a distinct reusable design family.

## Structured SVG contract

Every SVG is a complete Slide prototype under [`pptx-structure-interface.md`](../../references/pptx-structure-interface.md) §2. `{{...}}` strings are prototype copy; the native binding comes from `data-pptx-placeholder`. For the legacy boundary see §3 of the same interface.

For workspace paths, optional assets, and the other kinds, see the parent [`README.md`](../README.md).
