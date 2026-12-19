---
description: Deterministic profile selection and source boundaries for PPT Master's Generate PPTX workflow.
---

# Routing Rules

Generate PPTX is the only workflow. Load one runtime and only the profile and stages required by the request.

## 1. Runtime Selection

- **Default**: use [`generate-pptx`](./generate-pptx.md) unless OCR is selected below or §3 selects Quick.
- **Quick**: use [`quick-generate`](./profiles/quick-generate.md) without loading Default.
- **OCR**: only an explicit user selection of `OCR mode` / `OCR 模式` enters [`ocr-generate`](./profiles/ocr-generate.md). Images, a non-vision host, or a request to work faster do not select it. It handles source content with fixed layouts, not screenshot reconstruction, strict 1:1 Beautify, template workspaces, custom motion, or visual preview. If combined with a conflicting requirement, explain the conflict and resolve which outcome the user wants; do not switch silently. If selected, skip §2–5 and use only the OCR runtime.
- **Preconditions**: missing required source facts or assets block the selected profile. Image to PPTX requires a vision host and ordered page frames.
- **Output boundary**: deliver editable PPTX, optionally with written speaker notes. Voice synthesis, spoken audio tracks, subtitles, and video delivery are unsupported; do not substitute PPTX for a requested video without user agreement.

## 2. Existing PPTX Inputs

An existing `.pptx` may supply content and visual references for a new deck. Beautify preserves wording, page count, and order while rebuilding the visual design. For rewritten content or a different page sequence, use ordinary generation.

**Unsupported — source-preserving edits**: do not fill or edit an existing PPTX while keeping its native slides, add notes or motion to that file, or substitute visual regeneration when the user requires preservation.

## 3. Generate PPTX Profiles and Stages

| Condition | Behavior |
|---|---|
| Raster page frames → layered editable PPTX | [`image-to-pptx`](./profiles/image-to-pptx.md) (Quick-only; mutually exclusive with Beautify) |
| Existing PPTX keeping wording, count, and order 1:1 | [`beautify-pptx`](./profiles/beautify-pptx.md) (Quick only on explicit Quick intent, else Default) |
| Explicit quick/fast, skip-strategy, or direct SVG→PPTX (no preview/visual-review request) | Load [`quick-generate`](./profiles/quick-generate.md) directly without `generate-pptx.md` (mutually exclusive runtimes; page count never triggers/blocks Quick). Applies ≤1 supplied exact workspace root per kind (Layout precedes Deck; multi-kind root applies atomically; Layout/Deck produces explicit all-page structured SVG unless an explicit visual-only instruction keeps it flat, else flat) |
| Topic-only, or sources leave planning-critical factual gaps | [`topic-research`](./stages/topic-research.md) inside source intake (gaps only) |
| Existing PPTX used as content or reorganized into a new deck | Generate source intake (Default unless explicit Quick) |
| Default Generate reaches planning | Step 3 prepares candidates silently → Stage 1 confirms contract + template mode → non-free runs [`apply-template-workspace`](./stages/apply-template-workspace.md) before Stage 2 |
| Explicit template workspace root (outside Image to PPTX) | Default preserves as Stage-1 candidate; Quick validates/installs directly. `library` only on exact registered-index match, else `explicit`; consume workspace root, never inner `templates/` |
| Split-mode resume in fresh chat | [`resume-execute`](./stages/resume-execute.md) inside Generate |
| Deck-wide `colors.*` or universal `typography.font_family` substitution on a Default project | Load [`update_spec.py`](../scripts/docs/update_spec.md), honor its supported-key boundary, rerun final gate + Step 7 export |
| Post-delivery revision of a generated project | `generate-pptx.md` Revision Round or `quick-generate.md` §4 |
| Explicit spec refinement (`refine_spec: true`) | [`refine-spec`](./stages/refine-spec.md) after Design Spec Gate 1, before lock Gate 2 |
| Data charts authored | [`verify-charts`](./stages/verify-charts.md) before export |
| Explicit visual-review request (outside Image to PPTX) | Default + [`visual-review`](./stages/visual-review.md) before post-processing (explicit Quick + visual review falls back to Default; Image to PPTX keeps its own Quick recomposition check) |
| Preview/annotation request (outside Image to PPTX) | Default + [`live-preview`](./stages/live-preview.md) (explicit Quick + preview falls back to Default) |
| Deck-wide transitions / auto-advance / entrance without per-object motion | Load [`animations`](../references/animations.md) for export flags |
| `animations.json` exists, explicit per-slide/object motion, `design_spec.md §I` Custom Animations enabled, or Quick active-context Custom Animations enabled | [`customize-animations`](./stages/customize-animations.md) after final checker & notes, before export (§IX `Motion suggestion` never triggers it) |

## 4. Template and Master/Layout Boundary

**Hard rule — no direct structure grafting or in-place legacy upgrade**: never add Master/Layout/placeholder structure directly to an existing PPTX/SVG or migrate legacy contracts in place ([`pptx-structure-interface.md`](../references/pptx-structure-interface.md) §3). Structured generation requires an existing compatible Layout or Deck workspace. Free-design, brand-only, and style-only runs stay `pptx_structure.mode: flat`.

- **Raw PPTX** → source material only; not an installable template workspace.
- **Current workspace root + content** → Default Stage-1 candidate or explicit Quick direct application.
- **Request to create a reusable template workspace** → Unsupported; do not substitute a different output.

## 5. Template Selection Boundary

**Hard rule — index-derived roots only**: template discovery reads only `templates/{brands,styles,layouts,decks}/*_index.json` and optional `templates/local/{brands,styles,layouts,decks}/*_index.json`. Never scan directories to build a catalog or resolve a bare name/brand/style label to a local path on the user's behalf (treat bare labels as style brief unless the user explicitly asks to use templates). Unregistered workspaces require an explicit root.

- **Default Stage 1**: ordinary request initializes `free_design`; explicit template intent or any supplied exact root initializes `templates` (sole supplied root may preselect; multiple stay unselected). "What templates exist?" lists indexed workspace paths while keeping the explicit Stage-1 choice. Stage-1 ordering and delayed reading live in [`generate-pptx`](./generate-pptx.md) Steps 3–4.
- **Composition**: at most one root per kind (`brand`, `style`, `layout`, `deck`); Layout precedes Deck for structure.
