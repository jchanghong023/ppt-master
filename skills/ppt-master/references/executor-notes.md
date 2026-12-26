> See [`executor-base.md`](./executor-base.md) for the shared Executor core.

# Executor Speaker-notes Branch

Prepare and validate written PowerPoint speaker notes when enabled (Guided Mode: `design_spec.md §I`, enabled on legacy omission; Quick Mode: the active Speaker Notes decision). When disabled, do not create `notes/total.md`.

## 1. Complete Speaker-notes Document

**Format**: write one section per slide in `notes/total.md` in roster order, with `# <number>_<page_title>` or `# Slide <number>` headings and `---` separators. The body is the written speaker note; PowerPoint receives plain text, not the original Markdown syntax ([`svg-pipeline.md`](../scripts/docs/svg-pipeline.md)).

**Hard rule — explicitly final script**: when the user supplies a script as final, literal, or verbatim note content, preserve its exact wording and order. Preserve existing slide divisions unless the user permits changes; align the roster to those divisions. For unsegmented scripts, settle the roster first and split only at meaningful topic or argument boundaries. Resolve conflicting roster and script requirements before authoring; never silently repartition or rewrite a literal script.

**Early input**: after the roster is resolved and before SVG authoring, write the literal sections to `notes/total.md`. Use each section as its slide's written-note input, not as visible slide copy or a timing schedule. Reuse those sections at the final notes step.

**Default — original notes**: treat a draft script or transcript as source material, not as frozen wording. Write notes in one batch after the SVGs and inline expansions are complete, before `quick-verify`. Use natural presenter-facing prose, typically 2–5 sentences as content warrants. Use one language unless bilingual notes are confirmed; then keep the same content order in each language.

## 2. Final-SVG Grounding and Coverage

**Hard rule — final SVG is the visible page authority**: read every finalized `svg_output/<slide>.svg` in order alongside the plan/sources; never draft from the outline alone.

**Validation — literal notes**: each visible claim or relationship must agree with its assigned section. Every idea needing visual orientation has a matching visible element; supporting detail may stay in the notes. Repair the page or plan on mismatch, never the literal script.

**Original notes — coverage**: inventory each slide's title/subtitle and information-bearing direct-root `<g id>` (including structured slots):
- Text blocks / comparisons / processes: retain every distinct fact and link; weave short items causally or comparatively.
- Charts / tables / KPIs: capture the takeaway, decisive numbers/trend, comparison basis, implication, and material uncertainty — not every cell or tick.
- Quotes / semantic visuals: keep the key clause and attribution; explain visuals only from SVG + plan/sources, never guessed from pixels.
- Fact-check every ranking, comparison, caveat, named subject, and status against the final SVG and source material. Synthesize without reciting on-slide text.
- Omit static framing (backgrounds, decoration, chrome, page numbers, Master/Layout atoms); mention footers/sources only when attribution or uncertainty changes the argument.

Follow the presenter's reading order (claim → evidence/mechanism → implication/bridge), without implementation details such as SVG ids and coordinates.

## 3. Reading Mode for Original Notes

| `consumption_mode` | Notes emphasis |
|---|---|
| `text` | Interpret and connect a self-contained page; synthesize every distinct group |
| `balanced` | Link visible claim and evidence, explain trade-offs, bridge forward |
| `presentation` | Carry reasoning, context, and detail intentionally kept off sparse slides |

Put transitions naturally in the opening sentence. Return to Guided Mode Step 7 or `quick-generate.md` §4; `quick-verify` splits `notes/total.md` and verifies coverage.
