# Templates Guide: Selecting and Applying Existing Workspaces

[English](./templates-guide.md) | [Chinese](./zh/templates-guide.md)

---

A PPT Master template is a reusable workspace with one of four explicit kinds: **Brand** owns identity, **Style** owns portable communication method and visual defaults, **Layout** owns brand-neutral reusable page structure, and **Deck** owns a recurring presentation application together with integrated identity and structure. Layout and Deck workspaces include complete SVG prototypes with declared Master / Layout / slot contracts; Brand and Style intentionally have no SVG roster. Each workspace's `design_spec.md` declares exactly what that kind contributes.

This guide answers three questions:

1. [How do I use an existing template?](#1-use-an-existing-template)
2. [How do I verify native Master and Layout reuse?](#2-verify-native-master-and-layout-reuse)
3. [What are the limits of templates?](#3-template-boundaries)

## 60-second template path

Choose the route by the artifact you already have and the result you want:

| Starting point and goal | Route | Copy-ready request |
|---|---|---|
| A raw `.pptx`; keep its existing slide shells and replace content | **Edit Native PPTX** | `Fill projects/source/template.pptx with projects/source/content.md; keep its design and use only the pages that fit.` |
| An existing Brand/Style/Layout/Deck workspace; generate a fresh deck | **Generate PPTX** | `Make a deck from sources/report.pdf with template skills/ppt-master/templates/layouts/presentation_core/.` |

Do not pass a raw `.pptx` as a Generate PPTX template path. Use Edit Native PPTX to fill its existing pages or Generate to use it as source material for a new design.

Choose the workspace kind by what must be reused:

| Kind | Reuses | Native PowerPoint result |
|---|---|---|
| **Brand** | Color, typography, logo, voice, icon style | Identity constraints only. Generated pages remain Slide-local under one clean project Master and Blank Layout. |
| **Style** | Communication method, open page-role vocabulary, evidence/data rules, visual defaults, image/icon direction, and advisory review focus | Flat Slide-local pages. Style values seed final Stage 2 but do not become brand identity or reusable Layouts. |
| **Layout** | Brand-neutral page grammar, Master/Layout identities, semantic text roles, slots, and layout roster | A structured deck with reusable native Masters, named Layouts, and placeholders; identity, reading-mode typography, and communication application are resolved separately. |
| **Deck** | A recurring presentation family: descriptive application context, identity, page structure, and actual prototypes | A deck whose page/prototype application plan is derived by AI from the template and current content. |

Theme, Slide Master, Slide Layout, and Placeholder are native PowerPoint
objects, not additional workspace kinds. Brand and Layout rules are compiled
into those objects. Under `layout` reuse, semantic text roles come from Layout
while final font and type scale are resolved from identity and reading mode;
`mirror` instead keeps literal source formatting. A final Master may contain
both structural geometry and brand visuals even though their source contracts
stay separate.

The two rules that prevent most mistakes:

1. Default Generate [Step 3](../skills/ppt-master/workflows/generate-pptx.md#step-3-template-candidate-preparation) only prepares candidates. Stage 1 confirms the communication contract and free-design/template choice together.
2. Ordinary requests start in free design. Explicit template intent or any exact workspace root opens template mode; exactly one supplied root is preselected, while multiple roots remain unselected candidates. A non-free selection is installed after Stage 1 and before template-aware final Stage 2.

---

## 1. Use an existing template

### How selection works

Default Generate places template selection inside **Stage 1**, beside the
communication contract. The page first shows switchable
Free design / Use templates choices. Ordinary requests initialize Free design
and keep the detailed selectors collapsed. Explicit template intent or any
exact workspace root initializes Use templates and expands the registered
Brand/Style/Layout/Deck plus supplied-root candidates. Exactly one supplied root
is preselected; multiple roots remain unselected candidates. The system does
not infer a specific template from the topic.

> **Quick Generate exception:** Quick never opens that page. Exact roots in the
> request are validated and used directly, with at most one contribution per
> kind. Layout and Deck may coexist, with Layout taking structural precedence;
> a multi-kind root contributes all of its specs.
> No exact root means free design. Bare names still do not resolve. Quick is
> lockless, not structureless: free design and Brand/Style-only output stays
> flat, while an installed Layout/Deck structure owner remains explicit
> Master/Layout/slot metadata in the authored SVGs and exported PPTX.

### How to use the selector

On the Stage-1 page, choose Free design or Use templates. Only Use templates
reveals five compact dropdowns: one each for registered Brand, Style, Layout,
and Deck workspaces, plus one for exact roots supplied for this run. Each is
single-select and includes `None`; the complete selection may combine all four
distinct kinds but contains at most one of each kind. Layout supplies structure
when present; otherwise Deck does. The
specified-root channel contributes at most one workspace, atomically with every
kind it exposes. The lists
come only from the four built-in kind indexes plus any local kind indexes; the workflow never scans the template
directories. Send an exact Brand/Style/Layout/Deck workspace root in chat when
you want template mode opened and that sole path preselected. Anywhere in the
sentence is fine; the path just has to be unambiguous:

> "use this template: `skills/ppt-master/templates/layouts/presentation_core/`" ✅
> "use last deck's template: `projects/last_deck/`" ✅
> "make a product introduction with `/Users/me/Desktop/our_brand_v3/`" ✅

For every template kind, provide the **workspace root**, not its inner `templates/` directory. A root matching an indexed entry may appear as `library`; an unregistered root remains `explicit`. These labels record discovery, not priority. The path may point to a built-in workspace under `skills/ppt-master/templates/<kind>/<id>/`, an existing personal workspace under `skills/ppt-master/templates/local/<kind>/<id>/`, a project such as `projects/<name>/`, or another compatible workspace. Each selected root is validated as a unit. Installation maps its specs and assets once, installs only the effective structural roster (Layout when present, otherwise Deck), and ignores `exports/`.

Template selection shares the Stage-1 screen and submit action but remains a
separate sidecar decision. The communication goal (audience, intent, outcome,
core message, delivery context, and afterlife) is authored only from the
current request, source facts, conversation constraints, and project
initialization; a candidate's existence, summary, or prototypes never bend it.
Template facts already in context, such as an exact root's kind and canvas, may inform only the
recommended canvas and page range, and a canvas that differs from project
initialization is a visible Stage-1 decision. After the combined confirmation, a
non-free choice runs the common apply stage and installs the selected
workspaces into the project's `templates/`, `images/`, and `icons/`. Final
Stage 2 then compares the confirmed communication contract with that installed
state; `template_application` describes **how** to use it and never chooses
**which** template to use.

`template_application` is one natural-language paragraph, not a mode selector.
Explicit user instructions win; otherwise the AI reads every installed template
SVG, decides from the current content, and defaults to reference-led use when no
stronger fit exists. Reference-led use may redesign after studying the full
roster; augment-only preserves existing non-slot objects, permits slot edits,
and only adds; replacement-only changes information carriers while preserving
the rest. These are examples, not fixed options. Any prototype-specific exception
names the exact SVG basename. Quick makes and freezes the same paragraph only in
its active context instead of writing confirmation/spec artifacts.

> **Compatibility:** A workspace must expose its Design Spec under `templates/`. Flat-root packages and packages with legacy structure markers, such as atomic placeholders or unmapped Master/Layout metadata, are rejected rather than upgraded in place. See the [workspace contract](./templates-architecture.md).

### What does NOT select a template automatically

- **A bare template name in chat**: "presentation_core" / "China Telecom template" does not resolve implicitly or preselect a workspace. Choose the registered entry on the page or return its exact path in chat.
- **Style descriptions**: "McKinsey style" / "Google style" / "minimalist" / "Keynote style" remain design briefs. They never activate a workspace unless the user selects one or supplies its exact root.

This is intentional: the AI never makes a fuzzy or interpretive judgment about whether wording maps to a template. The Stage-1 mode switch is always available in Default Generate, while only an exact root selected from the indexed controls activates a workspace.

To browse in chat, ask "what templates are available?" The chat listing and Stage-1 selector use the same built-in and local indexes. Listing alone does not select anything; return one of those exact paths or make the choice on the page.

### Copy-ready examples

Use one workspace:

```text
Make a deck from projects/q3-report/sources/report.pdf.
Template workspace: skills/ppt-master/templates/layouts/presentation_core/
```

Combine identity and structure:

```text
Make a product-launch deck from projects/launch/sources/brief.md.
Brand workspace: skills/ppt-master/templates/brands/anthropic/
Layout workspace: skills/ppt-master/templates/layouts/presentation_core/
```

Reuse a compatible workspace from another project:

```text
Make a deck from projects/annual-report/sources/report.md.
Template workspace: projects/acme_template/
```

For chat-based explicit root selection, path labels are optional but exact roots are mandatory. The page's library selection already carries exact roots. The page allows one registered selection per kind and one specified root, and rejects only duplicate kinds. Layout and Deck may be selected together; Layout then owns structure while Deck retains its other segments. A specified multi-kind root is all-or-nothing; its exposed kinds cannot be selected again from the library.

You do not need to choose a template-use mode. Strategist reads the effective structural roster—Layout when present, otherwise Deck—and current content, then decides which pages to select, repeat, skip, reorder, or reorganize. Brand instead supplies identity constraints, while Style supplies direction/method defaults; both leave pages freely composed unless another workspace supplies structure. If you care about a specific boundary, state it in ordinary language in the same request—for example, “keep the cover and closing page exactly, choose suitable middle pages yourself” or “use only the visual language”. That explicit sentence wins over AI judgment.

### Template catalog

Built-in templates are organized into four kinds, each with a tracked discovery index:

- [`brands_index.json`](../skills/ppt-master/templates/brands/brands_index.json) — identity-only workspaces: color / typography / logo / voice / icon style, with no SVG page roster
- [`styles_index.json`](../skills/ppt-master/templates/styles/styles_index.json) — direction/method workspaces: communication method, evidence/data expression, visual defaults, and advisory review focus, with no SVG page roster
- [`layouts_index.json`](../skills/ppt-master/templates/layouts/layouts_index.json) — structure-only workspaces: canvas / page grammar / page types / SVG roster, with identity selected downstream
- [`decks_index.json`](../skills/ppt-master/templates/decks/decks_index.json) — recurring presentation applications with integrated identity, structure, and factual prototype descriptions

These four indexes plus any `templates/local/{brands,styles,layouts,decks}/*_index.json`
files are the complete registered-library source for the Default Stage-1 template
controls and chat discovery; directories are never scanned. Local indexes use
the same schema and are Git-ignored with their personal workspaces.
Ask "what templates are available?" for a readable list with exact workspace
paths. The kind-specific READMEs define their contracts. Full data model +
installation / segment-ownership rules: [`templates-architecture.md`](./templates-architecture.md).

### Free design vs template

Free design is **not** "no structure" or "no style" — the Strategist still plans the narrative, hierarchy, and visual system for that specific deck. Its generated pages use `pptx_structure.mode: flat`, so every visible object remains Slide-local. Brand-only and Style-only workspaces also stay `flat`; Brand supplies identity constraints, while Style supplies reusable method and visual-default seeds. Layout and Deck workspaces expose a reusable Master / Layout / slot contract. Strategist inspects the real prototypes and current content, then automatically decides whether to use that structure or only its visual language.

> Rule of thumb: use a Brand workspace when identity must be fixed; use a Style workspace when a repeatable method and visual direction should travel without page prototypes; use a Layout workspace when brand-neutral structure should be reused while purpose remains open; use a Deck when a branded structural system or recurring communication application should travel as one contract. Use free design when composition should grow only from the current content.

### A style brief is not a Style workspace

A **style brief** is interpretive language ("minimalist" / "Keynote-style" / "editorial") that the Strategist turns into concrete design choices for one deck. A **Style workspace** is an existing `kind: style` template with a reusable communication method and visual defaults. Select it in Default or supply its exact workspace root.

| | Style workspace | Style brief |
|---|---|---|
| How invoked | Stage-1 template selection or exact workspace root | Free-form description in your message; does not select a workspace |
| What it supplies | Reusable method, role/evidence discipline, and visual defaults; no identity truth or page prototypes | Intent that the Strategist interprets into mode, visual style, color, typography, icons, and imagery |
| Confirmation | Stored values seed final Stage 2; Brand/Deck identity and user-confirmed choices remain authoritative | No pre-authored values; the Strategist proposes concrete candidates and the user confirms them |
| Best for | Repeating a design/argument approach across projects without freezing pages | Expressing a desired feel for the current project only |

A style description and a Style workspace still go through different machinery: "minimalist" is interpretive language and stays in free design, while `templates/styles/<id>/` is a real registered workspace selected on the page or through an exact path. `kind: style`, final Stage-2 `visual_style`, and internal `template_reuse_scope: style` are separate axes.

### How style briefs are interpreted

The Strategist separates two independent choices:

- **Mode** controls how the deck communicates: `pyramid`, `narrative`, `instructional`, `showcase`, `briefing`, or a confirmed `custom` direction.
- **Visual style** controls how the pages look: built-ins such as `swiss-minimal`, `editorial`, `dark-tech`, `data-journalism`, `ink-wash`, and others, plus `custom`.

Any mode can pair with any visual style. Terms such as "Keynote-style product launch" may influence both axes — for example, a `showcase` narrative with a restrained high-whitespace visual system — but they are never a template lookup token. The user confirms the resulting choices before generation. The canonical catalogs live under [`references/modes/`](../skills/ppt-master/references/modes/) and [`references/visual-styles/`](../skills/ppt-master/references/visual-styles/).

---

## 2. Verify native Master and Layout reuse

For a generated deck that used a Layout or Deck workspace, verify the release artifact in Microsoft PowerPoint:

| Check | Expected result |
|---|---|
| **View → Slide Master** | The declared Master(s) and named Layouts are present. |
| **Home → New Slide** | The reusable Layout names appear in the layout picker under the intended Master. |
| Select a generated slide and inspect **Layout** | The slide is bound to its declared Layout, not a generic inferred layout. |
| Click a reusable content region | Template slots behave as native placeholders with the declared type and frame. |
| Add a new slide from one of the emitted Layouts | Master/Layout visuals and placeholder geometry appear without copying a finished content slide. |

Brand/Style use is intentionally different: both keep authored content Slide-local, so do not expect a reusable template Layout roster beyond the clean package scaffold. Brand supplies identity; Style supplies method/direction defaults.

Microsoft PowerPoint is the acceptance target for Master/Layout behavior. Keynote, WPS, and LibreOffice can open PPTX files but may normalize template structure.

---

## 3. Template boundaries

Common misconceptions to avoid:

- **A reusable template is a compatible workspace, not a raw `.pptx` or a review export.** Brand and Style workspaces have no SVG roster; Layout and Deck declare their structure in SVG prototypes. Export compiles only declared structure.
- **A template is not one undifferentiated "style skin".** Brand, Style, Layout, and Deck deliberately separate identity, direction/method, structure, and application so each segment can be reused or combined under an explicit ownership rule
- **A template does not make content decisions for you.** The Strategist still decides per-page which layout to use and whether to extend a variant. Templates offer candidates, not predetermined results
- **Generating from a workspace does not preserve a source PowerPoint byte-for-byte.** To keep an existing `.pptx` and its native slide design, use Edit Native PPTX.

---

## Related docs

- [Templates Architecture](./templates-architecture.md) — workspace schemas and installation rules
- [Edit Native PPTX](../skills/ppt-master/workflows/edit-native-pptx.md) — edit an existing PowerPoint while preserving its design
