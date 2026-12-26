---
description: Maintainer-only registry of PPT Master's route and supporting-workflow inventory.
---

# Workflow Registry

Maintainer-only inventory for adding, moving, or removing workflow documents. Runtime task execution does not consume this file.

## 1. Route Authority

| ID | Class | Authority path |
|---|---|---|
| `generate-pptx` | Top-level route | [`routing.md`](./routing.md) selects Quick Mode (default) [`profiles/quick-generate.md`](./profiles/quick-generate.md), Guided Mode (opt-in) [`generate-pptx.md`](./generate-pptx.md), or explicit OCR |

## 2. Supporting Documents

| ID | Class | Path | Parent / lifecycle slot |
|---|---|---|---|
| `ocr-generate` | Standalone generation profile | [`profiles/ocr-generate.md`](./profiles/ocr-generate.md) | Explicit local OCR; fixed layouts |
| `image-to-pptx` | Generation profile | [`profiles/image-to-pptx.md`](./profiles/image-to-pptx.md) | Quick Mode only, page-frame normalization plus text-removed base, native text, and checked registered layers |
| `beautify-pptx` | Generation profile | [`profiles/beautify-pptx.md`](./profiles/beautify-pptx.md) | Generate PPTX |
| `quick-generate` | Generation profile | [`profiles/quick-generate.md`](./profiles/quick-generate.md) | Quick Mode direct authoring and verified export |
| `apply-template-workspace` | Template-input stage | [`stages/apply-template-workspace.md`](./stages/apply-template-workspace.md) | Non-free Guided Mode Stage 1 selection after confirmation, or Quick Mode direct exact-root input |
| `topic-research` | Research/source-preparation stage | [`stages/topic-research.md`](./stages/topic-research.md) | Quick Mode §2 or Guided Mode Step 1 |
| `web-image-review` | Image-review stage | [`stages/web-image-review.md`](./stages/web-image-review.md) | Quick Mode §2 or Guided Mode Step 5, bounded multimodal review between web candidate-page save and promotion |
| `resume-execute` | Control stage | [`stages/resume-execute.md`](./stages/resume-execute.md) | Guided Mode Step 6 resume |
| `refine-spec` | Planning stage | [`stages/refine-spec.md`](./stages/refine-spec.md) | After Design Spec Gate 1, before lock Gate 2 |
| `verify-charts` | Quality gate | [`stages/verify-charts.md`](./stages/verify-charts.md) | Quick Mode §4 or Guided Mode Step 7 (before `quick-verify`) |
| `visual-review` | Quality gate | [`stages/visual-review.md`](./stages/visual-review.md) | Guided Mode Step 7 (optional opt-in before `quick-verify`) |
| `live-preview` | Editor stage | [`stages/live-preview.md`](./stages/live-preview.md) | Guided Mode preview / post-export |
| `customize-animations` | Post-processing stage | [`stages/customize-animations.md`](./stages/customize-animations.md) | Generate conditional export |
| `failure-recovery` | Governance | [`governance/failure-recovery.md`](./governance/failure-recovery.md) | Quick Mode and Guided Mode |

## 3. Maintenance Rules

1. Synchronize route changes with [`routing.md`](./routing.md).
2. Register profiles, stages, and governance files only in §2.
3. Keep commands and trigger procedures in the owning authority, not in this registry.
4. Update `scripts/prompt_audit_manifest.json` load sets and coverage in the same change.
5. Keep this registry out of runtime load sets.
