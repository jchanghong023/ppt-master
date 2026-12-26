# Existing Template Workspace Tools

Validate, preview, apply, or catalog an existing compatible template workspace.
A raw PowerPoint file is [source or reference material](project.md#inspect-one-off-visual-references),
not a template workspace. A compatible Layout or Deck enables structured
generation. If the user explicitly requests visual-only reuse, keep the new
deck flat; installing that workspace does not require borrowing its native
Master, Layouts, or slots.

## `svg_quality_checker.py --template-mode`

```bash
python3 skills/ppt-master/scripts/svg_quality_checker.py "<template_source>" --template-mode --canonical-authoring [--format <canvas_format>]
```

Globs `*.svg` in the template directory; skips `spec_lock.md` drift checks; enforces roster ↔ resolved Design Spec consistency as errors (orphan or missing files break the contract and, in library scope, the index); emits advisory warnings when a page lacks a conventional placeholder (silence them with a `placeholders:` frontmatter map); requires every SVG root to declare one output Master and Layout (zero-slot Layouts are valid); rejects ordinary Master/Layout `<g>` elements, nested structure markers, missing slot bounds, and carrier-bound slots without exactly one compatible carrier (only a validated compact authored-preset `<g>` — which may also serve as one `object` carrier — or an exact single clipped-picture effect `<g>` per `R30` is allowed as a fixed-layer group); validates cross-page Master equality and same-key Layout atom/slot equality; warns when distinct Layout keys have identical static framing/slot contracts. For `kind: brand` it validates the identity-only frontmatter/sections/colors/provenance/asset references; for `kind: style` the frontmatter, section/field shape, conditional custom and fallback values, portable ID, and one-file roster-free boundary. It validates the authoring contract, not the compiled OOXML package.

### Optional template sections

Registration and template-mode checks share the following section rules. Omitted
identity or direction sections leave those choices unrestricted. Keep the original
section numbers when skipping a section.

| Kind | Required sections | Conditional checks |
|---|---|---|
| Brand | `I. Brand Overview` and at least one concrete identity rule in II–VI | A section marked `unrestricted` contributes no lock. A palette requires one `primary` row matching `primary_color`, with `#RRGGBB` and `fact`, `approx` or `user` on every color row. Without a palette, `primary_color` may be omitted and the index stores an empty string. |
| Style | `I. Style Overview` with Style Name, Best Fit, Reusable Intent and Sources, plus at least one section from II–VI | Each included direction section needs one substantive rule or row. Catalog IDs, custom behavior and fallback tables are checked when supplied. Optional `VII. Review Focus` requires one `<!-- visual-review-trigger: explicit-user-only -->` and at least one check. |
| Deck | `I. Template Overview`, `IV. Signature Design Elements` and `V. Page Roster` | Frontmatter requires `primary_color`. A supplied Color Scheme must use `#RRGGBB` and match that primary. Older palettes may use a named swatch for the primary. Typography, Assets and Placeholder Overrides are optional. |

### Advisory slot capacity

```bash
python3 scripts/svg_quality_checker.py "<template_workspace_or_svg>" --template-mode --slot-capacity-report
```

This read-only mode prints JSON to stdout and creates no report or workflow log.
It does not run the quality gate or add errors/warnings. Use it when reviewing
an existing template and before locking typography. Each text carrier
reports its slot bounds, inherited font family/size/weight/tracking, line pitch
and representative Latin/CJK capacities measured with `text_measure.measure_text`
(including its calibration/headroom). Latin uses a stated letter sample; CJK uses
a full-width glyph. Actual text must still be measured. Line pitch comes from
declared `line-height`, explicit tspan baselines, or a clearly labeled 1.2em
estimate. If visible text uses tspans, it reads the first visible run and reports
mixed family/size variants separately. The estimate assumes uniform carrier typography and does not promise
a fixed capacity across fonts, mixed runs, languages or wrapping choices.
It also reports `baseline_allowed: [top + 0.85 * size, bottom - 0.35 * size]`
and the current `baseline` (plus `baselines` for multiple lines). Template-mode
validation applies the existing vertical overflow severity to placeholder
carriers even when their text is a `{{...}}` marker; marker length has no content-width contract.
Mirror workspaces also read `template_execution/<prototype>.text-slots.json`:
each selector produces a `source: mirror-text-slot` row using the source text
frame or measured geometry and effective typography. Empty results include a
`note`. Invalid bounds are reported as unavailable data, never as checker findings.

## `template_preview_pptx.py`

```bash
python3 skills/ppt-master/scripts/template_preview_pptx.py "<workspace_root>" [--force] [--native-charts-and-tables] [-o <distinct_path>]
```

Compiles the existing Layout or Deck roster into a structured preview at
`<workspace_root>/exports/<template_id>_template_preview.pptx`, creating
`exports/` on demand. It verifies one slide per prototype, the expected
PowerPoint Master/Layout graph, distinct Themes, and valid registration IDs.
For `standard` / `fidelity` it uses temporary sample text and verifies each
preview placeholder's type, index, and frame against its Layout. It leaves the
workspace prototypes unchanged and needs no `spec_lock.md`. Typed chart/table
slots compile natively; otherwise use `--native-charts-and-tables` to request
native objects explicitly. An existing output is replaced only with `--force`.

For authored `standard` and `fidelity` workspaces, preview and structured project
export compile the same PowerPoint theme for each Master. Project palette and
font locks take precedence. Brand owns the entire identity when installed,
otherwise Deck supplies it. The exporter samples missing colors and fonts from
the SVGs it compiles, including Master and Layout content. Each mirror Master
keeps its original XML from `source_themes.json`.

## `apply_template.py`

```bash
python3 skills/ppt-master/scripts/apply_template.py <project_path> --root <workspace_root> [--root <workspace_root> ...] [--dry-run] [--skip-validation]
```

Runs the install half of [`apply-template-workspace.md`](../../workflows/stages/apply-template-workspace.md) §4 for the roots supplied directly in Quick Mode or selected in Guided Mode Stage 1. It selects nothing. Each `--root` is a workspace root exposing `templates/design_spec.md` (library shape) or one `templates/design_spec.<kind>.<id>.md` per kind (project shape); an inner `templates/` directory is refused so sibling `images/` and `icons/` travel with the spec. Per root it runs `svg_quality_checker.py <root>/templates --template-mode --canonical-authoring` (`--skip-validation` when that already ran in the same turn), labels the root `library` when it exactly matches a registered root in either `templates/<kind_dir>/<id>/` or `templates/local/<kind_dir>/<id>/`, and `explicit` otherwise, and rejects a Style-only library package that carries `images/`, `icons/`, or `exports/`. It then resolves the structural owner (Layout when selected, otherwise Deck), maps every spec to `<project>/templates/design_spec.<kind>.<id>.md` with exactly one `> **Installed from**: \`<root>\` (library|explicit)` line under the H1, maps the owner's `templates/` roster and other non-bitmap structural files and every root's `images/` / `icons/` once, and refuses duplicate kinds, a root passed twice, and any destination that already exists with different bytes — all before writing; a byte-identical destination is reported as `[same]`, preserving content on reruns. A root equal to the target project is consumed in place; when a selected Layout supersedes that project's in-place Deck roster, the Deck's structural files are replaced by the Layout roster. `--dry-run` prints the mapping and receipt without writing. The last stdout line is the §5.3 completion receipt (`roots=…; sources=…; kinds=…; segments=…; active_roster=…; install=…; installed_specs=…`).

An existing compatible `mirror` workspace can include native payload and record
stores, source Themes, and an execution manifest with per-prototype text-slot
sidecars. The installer preserves these alongside the active roster. The
checker and exporter read them in memory to validate source geometry, slot
topology, and resources; they are not additional slide prototypes.

When an installed workspace becomes a new explicit source, the installer replaces the generated provenance block directly below the H1 with the current source. Older provenance lines do not accumulate; matching text elsewhere in the body is preserved.

The installer stages complete `templates/`, `images/`, and `icons/` trees on the target filesystem, verifies every mapped file and the final spec/roster/asset set, then publishes by directory rename. A publication failure rolls back all earlier renames, including removed Deck files and any previous receipt. If rollback itself fails, the error identifies retained backups for recovery. This is exception rollback across directories, not a single filesystem transaction or a process-crash recovery protocol.

Successful installation also writes `<project>/template_install.json` in that transaction. Its version-1 object records `project`, `roots` (canonical roots, source labels, kinds, spec paths/identities, and source SHA-256 fingerprints), `installed_specs`, `active_roster` (root, kind, and structural file paths, or `null`), and `files` (installed relative paths → SHA-256). A spec's source and installed fingerprints differ by design because installation writes the current provenance line under its H1. `selection_sha256` binds a UI installation to its frozen Stage-1 snapshot; it is `null` for installations without a UI selection. If `confirm_ui/template_selection.json` exists, the supplied roots and their bytes must match it before installation. Confirm UI checks this machine receipt and installed content before exposing or accepting Stage 2; a textual provenance line is insufficient.

## `register_template.py`

```bash
python3 skills/ppt-master/scripts/register_template.py <template_id> --kind brand|style|layout|deck [--dry-run] [--builtin]
python3 skills/ppt-master/scripts/register_template.py --kind brand|style|layout|deck --rebuild-all [--builtin]
```

Catalogs an already-existing workspace; it does not create template assets.
Defaults to the Git-ignored personal library at
`templates/local/<kind_dir>/<template_id>/`. It derives the entry from the
workspace's `templates/design_spec.md` and any SVG roster, then updates the
matching index. `--builtin` targets the distributed library and its tracked
indexes. `--rebuild-all` rebuilds only the selected kind and layer;
`--dry-run` validates without writing.

IDs match Python's Unicode-aware `\w[\w.-]*`, excluding `.` / `..` and trailing
dots. Registration rejects IDs already indexed in the other layer. Guided Mode
Stage-1 controls and chat discovery use both layers; see
[Template Selection Boundary](../../workflows/routing.md#5-template-selection-boundary).
