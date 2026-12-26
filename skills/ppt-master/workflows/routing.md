---
description: Deterministic profile selection and source boundaries for PPT Master's Generate PPTX workflow.
---

# Routing Rules

Generate PPTX is the only route. Select one runtime silently and load only its required profile and stages. This file governs selection; the selected runtime governs execution.

## 1. Runtime Selection

- **Quick Mode** is the default at every page count. Use **Guided Mode** only on the triggers in §3. Never ask the user to choose a mode for an ordinary request.
- **OCR**: only explicit `OCR mode` / `OCR 模式` selects [`ocr-generate.md`](./profiles/ocr-generate.md). Images, a non-vision host, and a request for speed do not trigger it. OCR generates new editable slides from recognized content using fixed layouts. It does not support screenshot reconstruction, 1:1 Beautify, template workspaces, custom motion, or visual preview. If an explicit OCR request conflicts with another requirement, explain the conflict and resolve the desired outcome; never switch silently. Once selected, use only that runtime and skip §§2–5.
- **Preconditions**: missing required facts, source assets, or a vision host for Image to PPTX block the selected profile. Name the missing requirement and stop that route.
- **Output boundary**: deliver a new editable PPTX, optionally with written notes, visual motion, and timed or kiosk playback. Audio (including sound cues and voice), subtitles, video, native edits to the supplied deck, and reusable-template creation are unsupported. Do not substitute a different output without the user's agreement.

## 2. Existing PPTX Inputs

An existing deck may supply content, a one-off style/layout reference, or the frozen slide roster for Beautify. A request to rewrite, split, merge, or reorder content uses ordinary Generate. For an ambiguous request, ask one question only when the distinction between new generation and preserving the native deck is material. Never patch a supplied file, retain its native shell, or add notes or motion to it in place.

## 3. Generate PPTX Profiles and Stages

| Condition | Behavior |
|---|---|
| Ordinary sources, topic alone, fixed upfront constraints, one-off visual reference PPTX(s) + new content, or exact compatible template roots | **Quick Mode (default)** — [`quick-generate.md`](./profiles/quick-generate.md). Author in one pass without confirmation, spec, or lock. Unspecified choices stay unrestricted. Derive the native theme from finished SVGs |
| Explicit planning or confirmation, Confirm UI, interactive palette/constraint setup, outline review, `spec_review`, cross-session `split`, `live-preview`, `visual-review`, or interactive template selection (including same-kind comparisons) | **Guided Mode** — [`generate-pptx.md`](./generate-pptx.md). Stage 1 contract, template choice, optional reference doc → template install if selected → Stage 2 constraint board (Unrestricted by default, with non-binding content suggestions) → locked-only `design_spec.md` → optional review → `compile-lock` → author and verify |
| Explicit “Guided Mode”, “引导模式” or “常规模式” (also “Advanced Mode” or “高级模式”) | Stay in Guided Mode even when choices are delegated. Follow [`confirm-surface.md`](../references/confirm-surface.md) §1 for delegated confirmation |
| Raster page frames → layered editable PPTX | [`image-to-pptx.md`](./profiles/image-to-pptx.md), Quick Mode only, requires vision and ordered page frames |
| Explicit PPTX re-layout preserving wording, count, and order 1:1 | [`beautify-pptx.md`](./profiles/beautify-pptx.md), Quick Mode by default or Guided Mode on the triggers above; never combine with Image to PPTX |
| Topic-only, or sources leave planning-critical factual gaps | [`topic-research.md`](./stages/topic-research.md) inside source intake (gaps only) |
| Explicit template workspace root (outside Image to PPTX) | Quick Mode validates and installs directly; Guided Mode keeps it as a Stage 1 candidate. See §5 |
| Split-mode resume in fresh chat | [`resume-execute.md`](./stages/resume-execute.md) in Guided Mode |
| Deck-wide `colors.*` or universal `typography.font_family` substitution in a Guided Mode project | Load [`update_spec.py`](../scripts/docs/update_spec.md), honor its supported-key boundary, rerun the final gate and Step 7 export |
| Post-delivery revision of a generated project | [`quick-generate.md`](./profiles/quick-generate.md) §4 or [`generate-pptx.md`](./generate-pptx.md) Revision Round |
| Outline or spec review (`spec_review`, `refine_spec: true`) | Guided Mode + [`refine-spec.md`](./stages/refine-spec.md) after Design Spec Gate 1, before `compile-lock` Gate 2 |
| Data charts authored | [`verify-charts.md`](./stages/verify-charts.md) before export |
| Explicit visual review (outside Image to PPTX) | Guided Mode + [`visual-review.md`](./stages/visual-review.md) before post-processing; Image to PPTX keeps its own recomposition check |
| Preview/annotation request (outside Image to PPTX) | Guided Mode + [`live-preview.md`](./stages/live-preview.md) |
| Deck-wide transitions / timed advance / kiosk playback / entrance without per-object motion | Load [`animations.md`](../references/animations.md) for export flags |
| `animations.json` exists, explicit per-slide/object motion, `design_spec.md` §I Custom Animations enabled, or Quick Mode active-context Custom Animations enabled | [`customize-animations.md`](./stages/customize-animations.md) after SVG pages and enabled notes exist, before `quick-verify`. A §IX `Motion suggestion` alone never triggers it |

## 4. Template and Master/Layout Boundary

**Hard rule — no direct structure grafting or in-place legacy upgrade**: never add Master/Layout/placeholder structure directly to an existing PPTX/SVG or migrate legacy contracts in place ([`pptx-structure-interface.md`](../references/pptx-structure-interface.md) §3). Structured generation requires an existing compatible Layout or Deck workspace. Free design, Brand only, and Style only are flat.

- **Raw PPTX as content** → use the selected runtime's source intake. Raw PPTX is never an installable template workspace.
- **Raw PPTX as one-off visual reference** → use the selected runtime's `project_manager.py inspect-reference` to inspect style and layout while authoring fresh slides from the new content. Keep reference-only PPTXs out of `sources/`.

## 5. Template Selection Boundary

**Hard rule — index-derived roots only**: template discovery reads only `templates/{brands,styles,layouts,decks}/*_index.json` and optional `templates/local/{brands,styles,layouts,decks}/*_index.json`. Never scan directories to build a catalog or resolve a bare name/brand/style label to a local path. Treat bare labels as brief cues unless the user explicitly asks for templates. Unregistered workspaces require an explicit root.

- **Guided Mode, Stage 1** — default to `free_design`; explicit template intent or a supplied exact root defaults to `templates` (a sole supplied root may preselect; multiple stay unselected). “What templates exist?” lists indexed workspace paths while retaining the explicit Stage 1 choice. See [`generate-pptx.md`](./generate-pptx.md) Steps 3–4 for ordering and delayed reads.
- **Composition** — apply roots atomically via [`apply-template-workspace.md`](./stages/apply-template-workspace.md), at most one per kind (`brand`, `style`, `layout`, `deck`). Layout precedes Deck. Either requires structured SVG on every page unless explicitly visual-only.
