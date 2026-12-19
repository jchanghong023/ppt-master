---
description: Deterministic selection between PPT Master's two top-level artifact routes.
---

# Routing Rules

Sole route-selection authority for PPT Master. Pick exactly one top-level route, then load only its owned runtime authority and triggered supporting files. On conflict with any route summary elsewhere, this file wins for selection; once selected, the runtime authority owns execution.

## 1. Routing Discipline

- **Two routes only**: Generate PPTX or Edit Native PPTX. Profiles, stages, and governance files refine one selected route and never compete as routes.
- **No route menus**: when §2 resolves the request, enter it directly. Ask one discriminator question only on an ambiguous existing-deck request: visually regenerate (Generate) or preserve the native deck and edit it (Edit Native PPTX)?
- **Preconditions**: honor explicit route overrides only when preconditions hold; if a prerequisite is missing, state it and stop that route.

## 2. Top-Level Route Matrix

| Route | Request shape | Authority | Preconditions | Mutation & Output |
|---|---|---|---|---|
| **Generate PPTX** | Create, reconstruct, or visually regenerate a presentation/video from sources or topic; templates optional | [`image-to-pptx`](./profiles/image-to-pptx.md) (always Quick); [`beautify-pptx`](./profiles/beautify-pptx.md) (Default or Quick); ordinary [`generate-pptx`](./generate-pptx.md) / [`quick-generate`](./profiles/quick-generate.md) | Facts exist or research can gather them; Image to PPTX needs a vision host + ordered page frames | Hand-author SVG pages → export new PPTX (Default writes spec/lock; Quick skips them; either may add narrated PPTX/MP4) |
| **Edit Native PPTX** | Keep an existing PPTX's native design: fill with new content, edit/restructure slides, or add notes/narration/timings/transitions with slides untouched | [`edit-native-pptx`](./edit-native-pptx.md) | Source PPTX exists (new material only when content changes) | `pptx_to_svg.py --roundtrip`: unchanged slides byte-for-byte, edited slides rebuild only edited objects → new PPTX in `exports/` |

## 3. Generate PPTX Profiles and Stages

| Condition | Behavior |
|---|---|
| Raster page frames → layered editable PPTX | [`image-to-pptx`](./profiles/image-to-pptx.md) (Quick-only; mutually exclusive with Beautify) |
| Existing PPTX keeping wording, count, and order 1:1 | [`beautify-pptx`](./profiles/beautify-pptx.md) (Quick only on explicit Quick intent, else Default) |
| Recorded, self-running, or video-directed delivery | Load [`video-design`](../references/video-design.md) inside the selected runtime before planning |
| Explicit quick/fast, skip-strategy, or direct SVG→PPTX (no preview/visual-review request) | Load [`quick-generate`](./profiles/quick-generate.md) directly without `generate-pptx.md` (mutually exclusive runtimes; page count never triggers/blocks Quick). Applies ≤1 supplied exact workspace root per kind (Layout precedes Deck; multi-kind root applies atomically; Layout/Deck produces explicit all-page structured SVG unless an explicit visual-only instruction keeps it flat, else flat) |
| Topic-only, or sources leave planning-critical factual gaps | [`topic-research`](./stages/topic-research.md) inside source intake (gaps only) |
| Existing PPTX redesigned (split/merged/re-outlined) | Generate source intake (Default unless explicit Quick). Dropping/reordering/repeating without redesign → Edit Native PPTX |
| Default Generate reaches planning | Step 3 prepares candidates silently → Stage 1 confirms contract + template mode → non-free runs [`apply-template-workspace`](./stages/apply-template-workspace.md) before Stage 2 |
| Explicit template workspace root (outside Image to PPTX) | Default preserves as Stage-1 candidate; Quick validates/installs directly. `library` only on exact registered-index match, else `explicit`; consume workspace root, never inner `templates/` |
| Split-mode resume in fresh chat | [`resume-execute`](./stages/resume-execute.md) inside Generate |
| Deck-wide `colors.*` or universal `typography.font_family` substitution on a Default project | Load [`update_spec.py`](../scripts/docs/update_spec.md), honor its supported-key boundary, rerun final gate + Step 7 export |
| Post-delivery revision | `generate-pptx.md` Revision Round, `quick-generate.md` §4, or `edit-native-pptx.md` §7 |
| Explicit spec refinement (`refine_spec: true`) | [`refine-spec`](./stages/refine-spec.md) after Design Spec Gate 1, before lock Gate 2 |
| Data charts authored | [`verify-charts`](./stages/verify-charts.md) before export |
| Explicit visual-review request (outside Image to PPTX) | Default + [`visual-review`](./stages/visual-review.md) before post-processing (explicit Quick + visual review falls back to Default; Image to PPTX keeps its own Quick recomposition check) |
| Preview/annotation request (outside Image to PPTX) | Default + [`live-preview`](./stages/live-preview.md) (explicit Quick + preview falls back to Default) |
| Deck-wide transitions / auto-advance / entrance without per-object motion | Load [`animations`](../references/animations.md) for export flags |
| `animations.json` exists, explicit per-slide/object motion, `design_spec.md §I` Custom Animations enabled, or Quick active-context Custom Animations enabled | [`customize-animations`](./stages/customize-animations.md) after final checker & notes, before export (§IX `Motion suggestion` never triggers it) |
| Explicit narration or `§I` Narration Audio enabled (or confirmed in Edit Native plan) | [`generate-audio`](./stages/generate-audio.md) after notes readiness (audio requires notes on every output slide) |

## 4. Template and Master/Layout Boundary

**Hard rule — no direct structure grafting or in-place legacy upgrade**: never add Master/Layout/placeholder structure directly to an existing PPTX/SVG or migrate legacy contracts in place ([`pptx-structure-interface.md`](../references/pptx-structure-interface.md) §3). Structured generation requires an existing compatible Layout or Deck workspace. Free-design, brand-only, and style-only runs stay `pptx_structure.mode: flat`.

- **Raw PPTX called a template + new content** → Edit Native PPTX.
- **Current workspace root + content** → Default Stage-1 candidate or explicit Quick direct application.
- **Request to create a reusable template workspace** → Unsupported; do not substitute a different output.

## 5. Native and Shared Post-Processing Boundary

Generated projects run [`generate-audio`](./stages/generate-audio.md) and [`customize-animations`](./stages/customize-animations.md) on their project tree; finished PPTXs whose visible slides must stay intact use Edit Native PPTX (which invokes the same audio rules and writes requested motion as an overlay per [`animations.md`](../references/animations.md)).

## 6. Template Selection Boundary

**Hard rule — index-derived roots only**: template discovery reads only `templates/{brands,styles,layouts,decks}/*_index.json` and optional `templates/local/{brands,styles,layouts,decks}/*_index.json`. Never scan directories to build a catalog or resolve a bare name/brand/style label to a local path on the user's behalf (treat bare labels as style brief unless the user explicitly asks to use templates). Unregistered workspaces require an explicit root.

- **Default Stage 1**: ordinary request initializes `free_design`; explicit template intent or any supplied exact root initializes `templates` (sole supplied root may preselect; multiple stay unselected). "What templates exist?" lists indexed workspace paths while keeping the explicit Stage-1 choice. Stage-1 ordering and delayed reading live in [`generate-pptx`](./generate-pptx.md) Steps 3–4.
- **Composition**: at most one root per kind (`brand`, `style`, `layout`, `deck`); Layout precedes Deck for structure.
