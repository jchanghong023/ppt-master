# Troubleshooting

## Validation Failed

1. In Guided Mode, compile the approved Design Spec before validation.

```bash
python3 scripts/project_manager.py compile-lock <project_path>
python3 scripts/project_manager.py validate <project_path>
```

2. Fix missing files or invalid directories reported by the validator.
3. Re-run validation before post-processing or export.

## SVG Preview Looks Wrong

1. Check the file path and filename.
2. Confirm naming conventions are consistent.
3. To diagnose a standalone SVG preview, run the optional preview builder.

```bash
python3 scripts/finalize_svg.py <project_path>
python3 -m http.server --directory <project_path>/svg_final 8000
```

`svg_final/` is the visual-preview artifact and may be inserted into PowerPoint as an SVG picture. Fix authored content in `svg_output/`, then regenerate `svg_final/`; do not edit the derived preview as the source.

## Speaker Notes Do Not Split

In `notes/total.md`, give each SVG a matching heading such as `# Slide 1`
or `# 01_cover` and a non-empty body. Horizontal separators are optional.
To isolate a mapping error, run the splitter directly.

```bash
python3 scripts/total_md_split.py <project_path>
```

## PPT Export Quality Issues

Use the [recommended pipeline](svg-pipeline.md#recommended-pipeline) in either mode.

```bash
python3 scripts/project_manager.py quick-verify <project_path> --json
```

Resolve the reported `failed_step`. If `preview_status` is `passed`, inspect the
contact sheet once. Make at most one round of visual repairs in `svg_output/`
and rerun verification after changes. For a passing receipt, run
`python3 scripts/svg_to_pptx.py <project_path> --publish-draft`.
If preview generation was skipped, ignore stale renders and report any requested
PDF as blocked. Native export reads `svg_output/` directly.
The optional `svg_final/` preview and `-s final` override are diagnostic aids.

## Inserted SVG Does Not Convert Cleanly to Shapes

PowerPoint's manual Convert-to-Shape behavior is unsupported. `svg_final/` is supported only as a visual preview / SVG picture. Use the native PPTX generated from `svg_output/` when editable DrawingML shapes are required.

## Dependency Checklist

Most tools use the standard library. Install extra dependencies only when needed:

```bash
pip install -r requirements.txt
```

Important optional packages:
- `python-pptx` for PPTX export
- `Pillow` for image utilities
- `numpy` for watermark removal
- `PyMuPDF` for PDF conversion (AGPL-3.0; only needed for PDF sources, see conversion.md)
- `google-genai` for Gemini image generation
