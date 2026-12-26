# Getting Started

[English](./getting-started.md) | [Chinese](./zh/getting-started.md)

---

Create your first editable PowerPoint deck, then see how to use templates, preview changes, add written speaker notes, and set up playback. Follow the **Full guide →** links for details.

- [Set up the installation and working folders](#set-up-the-installation-and-working-folders)
- [Start from a template](#start-from-a-template)
- [Generate your first deck](#generate-your-first-deck)
- [Quick Mode](#quick-mode)
- [Guided Mode](#guided-mode)
- [OCR mode](#ocr-mode)
- [Live preview & visual edits](#live-preview--visual-edits)
- [Animations & transitions](#animations--transitions)
- [Written speaker notes](#written-speaker-notes)
- [Self-running slideshows](#self-running-slideshows)
- [When something goes wrong](#when-something-goes-wrong)

---

## Set up the installation and working folders

Before starting the agent, keep these three directories separate:

| Directory | What it is | Where it comes from |
|---|---|---|
| **Installed skill directory** | The PPT Master package containing `SKILL.md`, `requirements.txt`, workflows, and scripts | In a clone or source ZIP, this is `skills/ppt-master/`; for standalone use, it is the copied directory inside your AI tool's skills folder |
| **Working folder** | A persistent, writable folder that you open in the agent | For a full-repository clone or repository ZIP, normally the repository root; for skill-only installation, choose your own folder—it does not have to be the installed skill directory |
| **Active project** | One generation run's sources, authored SVG, reports, backups, and exports | The agent initializes it under `<working-folder>/projects/<generated-project-name>/` and reports the exact path |

On Windows, the [OMP installer](../README.md#快速开始) sets up Python and the dependencies automatically. Restart OMP in your working folder and skip the manual installation steps below.

Manual installation needs Python 3.10–3.14 and an installed, authenticated agent host that can read and write the working folder and run shell commands. For a full-repository clone or repository ZIP, install dependencies from the repository root:

```bash
python3 -m pip install -r requirements.txt
```

For a skill-only installation, first locate the installed or extracted directory that contains the skill's `SKILL.md` and `requirements.txt`, then install from that path:

```bash
python3 -m pip install -r "<installed-skill-dir>/requirements.txt"
```

After installation, start the agent in the **working folder**, not in the host-managed skill cache. Follow the [repository setup instructions](../README.md#快速开始) to get this fork, then explicitly invoke the skill. The runtime entry point is [`SKILL.md`](../skills/ppt-master/SKILL.md).

### Manual single-directory skill install

If your AI tool loads skills from a local skills directory (denoted `<agent-skills-dir>` below), install **only** the self-contained `skills/ppt-master/` directory. Do not clone the whole repository into `<agent-skills-dir>/ppt-master/`:

- The repository root is a workspace checkout (`AGENTS.md` / `CLAUDE.md`, `docs/`, `projects/`) and has no top-level `SKILL.md` (`SKILL.md` sits at `skills/ppt-master/SKILL.md`), so skill loaders that expect `<skill-dir>/SKILL.md` directly will miss it, while `.git/` and non-skill workspace files are pulled into your `skills/` folder. Running `git sparse-checkout` inside `<agent-skills-dir>/ppt-master/` also keeps `.git/` and leaves `SKILL.md` nested under `skills/ppt-master/`.

Choose one of two clean single-directory layouts:

1. **Copy the skill from this fork's source archive**:
   - Download and extract the repository ZIP as shown in the [setup instructions](../README.md#快速开始).
   - Copy the entire `skills/ppt-master/` directory from the extracted repository to `<agent-skills-dir>/ppt-master/`.
   - Install dependencies: `python3 -m pip install -r "<agent-skills-dir>/ppt-master/requirements.txt"` (use `python` on Windows if `python3` is unavailable).
2. **Optional — link from an external Git clone (keeps `update_repo.py` updates working)**:
   - Requires a host that follows directory links and can read files outside `<agent-skills-dir>`.
   - Clone the repository to an ordinary folder outside `<agent-skills-dir>` (denoted `<repo-root>` below). Make sure `<agent-skills-dir>` exists and `<agent-skills-dir>/ppt-master` does **not** already exist (move or remove any previous copy first; otherwise `ln -s` nests the link inside the existing directory and PowerShell `Junction` errors).
   - Link only `<repo-root>/skills/ppt-master` using absolute paths:

   ```bash
   # macOS / Linux
   ln -s "<repo-root>/skills/ppt-master" "<agent-skills-dir>/ppt-master"
   ```

   ```powershell
   # Windows (PowerShell — directory junction requires no Administrator privileges)
   New-Item -ItemType Junction -Path "<agent-skills-dir>\ppt-master" -Target "<repo-root>\skills\ppt-master"
   ```

   - Install dependencies with `python3 -m pip install -r "<agent-skills-dir>/ppt-master/requirements.txt"` (equivalent to `<repo-root>/requirements.txt`; use `python` on Windows if `python3` is unavailable). Later updates continue to work via `python3 "<repo-root>/skills/ppt-master/scripts/update_repo.py"`. If you use a `.env` file for image/search keys, place it in your **working folder** or `~/.ppt-master/.env` rather than relying on `<repo-root>/.env`.

**Quick layout check**: confirm that `<agent-skills-dir>/ppt-master/SKILL.md` and `<agent-skills-dir>/ppt-master/workflows/routing.md` both exist directly inside the installed directory and that no `.git` directory sits there, then start your agent in a separate **working folder** (not inside `<agent-skills-dir>`).

---

## Start from a template

**Optional.** By default PPT Master uses **free design** — you don't need a template, and you can skip to the next section. Reach for one when a deck must reuse a brand identity, a communication/design method, a fixed layout set, or a recurring deck application.

Quick Mode applies the exact root of an existing compatible Brand, Style, Layout, or Deck workspace. Ask to compare or choose templates in Guided Mode. In either mode, a bare template name or an inner `templates/` directory does not select a workspace. Ask for visual-only reuse if you want a flat deck without the template's native Master/Layout structure.

```
You: Make a deck from sources/report.pdf with template skills/ppt-master/templates/layouts/presentation_core/
```

A raw `.pptx` is not a template workspace. Supply one or more reference decks alongside your new material to borrow visual style or layout rhythm for a new deck. The agent keeps references separate from content sources.

Full guide → [Templates Guide](./templates-guide.md)

---

## Generate your first deck

Once the environment and working folder above are ready, the whole loop is three steps:

1. **Provide source material** the agent can read: PDF, DOCX, PPTX, Markdown, a URL, or text pasted into chat. You do not need to create the project directory. To redesign a PPTX while keeping its slide count, order, and wording, ask for [Beautify](../skills/ppt-master/workflows/profiles/beautify-pptx.md).
2. **Explicitly invoke `ppt-master`** and say what to turn into a deck. The agent initializes the project under your working folder's `projects/` directory, imports file sources, and reports its exact path. Pasted text stays in the conversation. For example:
   ```
   You: Make a deck from <path-to-report.pdf>
   You: Turn this text into a deck: <paste your text>
   ```
3. **Get an editable `.pptx`** at `<active-project>/exports/<project-name>_<timestamp>.pptx` unless you explicitly requested another output path. For a full-repository clone or repository ZIP this is commonly `<repository-root>/projects/<generated-project-name>/exports/...`; for skill-only installation it is `<working-folder>/projects/<generated-project-name>/exports/...`. Use the exact active-project path reported by the agent rather than looking for an unqualified repository-root `exports/`.

The agent picks the mode from your request without showing a menu. Stating your requirements up front goes straight to [Quick Mode](#quick-mode). Asking to confirm constraints upfront, supply a reference spec document, or review the outline first selects [Guided Mode](#guided-mode), even if you also ask for a quick turnaround.

---

## Quick Mode

Quick Mode is the default. State any constraints up front. The AI makes the remaining choices without a confirmation round.

```
You: Make a deck from sources/report.pdf.
You: Turn this report into about 8 slides with a dark corporate look.
```

**Templates and reference decks.** Supply up to one exact workspace root per kind (Brand, Style, Layout, Deck) to reuse existing template rules. A Layout or Deck normally yields native Master/Layout/placeholder structure unless you request visual-only reuse. For a one-off deck, provide new material and the reference `.pptx` files separately. The agent inspects visual SVGs, colors, fonts, and available assets under `analysis/reference_decks/`, not `sources/`. Contact-sheet preview is optional and needs LibreOffice. The agent authors new slides from the new material.

**Materials.** The AI converts sources, researches factual gaps, and prepares images and icons as needed. It authors editable shapes, charts, tables, and math directly. If an irreplaceable file is missing, the AI asks for it. If automated image generation or required slicing fails after retries, it continues with editable text, SVG, or prepared assets and reports the substitution.

**Delivery.** Quick Mode verifies the draft before publishing. It derives the PowerPoint theme for flat decks from finished SVGs and skips the separate `svg_final/` preview. Decisions stay in the current session. If context is lost before delivery, start again. Afterward, `reconstruct-spec` can document the finished deck in `analysis/design_spec.as-built.md`. This report cannot recover unrecorded design intent.

[Quick Mode workflow](../skills/ppt-master/workflows/profiles/quick-generate.md)

---

## Guided Mode

Ask to confirm constraints upfront, supply a reference document, or review the outline before authoring. You can also request Guided Mode by name.

Stage 1 confirms optional `reference_doc`, communication inputs, canvas, and template choice. After any selected templates are installed, Stage 2 opens a single-screen constraint board where every unspecified dimension defaults to **Unrestricted** — you only fill hard constraints (such as `custom_requirements`, page count, image usage, delivery purpose, or optional visual locks) and choose whether to plan a detailed outline, without AI-generated style directions locking you in. The agent records your decisions in `design_spec.md` and compiles `spec_lock.md` from it.

“Use Guided Mode and choose for me” delegates both stages to the agent. It summarizes its choices in chat without opening the confirmation page.

[Guided Mode workflow](../skills/ppt-master/workflows/generate-pptx.md)

---

## OCR mode

Invoke `ppt-master` and explicitly say: “Use OCR mode to make an editable PowerPoint from these meeting notes and screenshots.”

Text goes straight into the content plan. All images go through local `jchocr`, even on vision-capable hosts. If the tool is missing or fails, generation stops with an error. Images supply content, not slide backgrounds or replica layouts.

The AI writes the slide content; the program lays out covers, key points, key metrics, trend charts, and comparison tables. It adds pages rather than shrinking crowded content. Text, charts, and tables remain editable. Use Quick Mode or Guided Mode when you need custom visuals instead of fixed layouts.

---

## Live preview & visual edits

When you request live preview, Guided Mode opens a browser preview at the URL reported by the launcher while the deck is being generated. It prefers `http://localhost:6060` and uses the next free port when `6060` is occupied.

- **Watch pages render live** as the AI produces them.
- **Edit directly, no AI** — select an element to change its text, color, font, or size in the side panel; drag it to reposition, or nudge with the arrow keys (`Shift` = 10px). `Ctrl+Z` undoes. Edits preview instantly and write to `svg_output/` when you click **Apply changes**.
- **Or annotate for the AI** — click an element, type what you want changed, click **Add annotation** to stage it, then click **Apply changes** to write the annotation markers to `svg_output/`. Return to chat and say "apply my annotations"; the AI rewrites that region and re-exports the PPTX.

PPT Master was chat-only by design; visual editing was folded in after enough users asked for it (built on [@WodenJay](https://github.com/WodenJay)'s [PR #85](https://github.com/hugohe3/ppt-master/pull/85)).

Full guide → [Live Preview Stage](../skills/ppt-master/workflows/stages/live-preview.md)

---

## Animations & transitions

Ordinary generation in Quick Mode and Guided Mode creates `animations.json` by default unless you request a static deck. PowerPoint stores transitions and object animation as native OOXML. Standalone CLI export without a sidecar defaults to a `fade` transition and no object animation. Use `-a auto` or one of the 203 `entrance_*` / `emphasis_*` / `path_*` / `exit_*` presets for deck-wide effects. The 29 former short names remain valid for compatibility.

Animation settings are strict: unknown effects or Start modes, invalid timing values, and missing sidecar targets fail instead of silently becoming another effect. Before the result replaces an existing output, PPT Master reads the candidate package back and checks timing placement, IDs, shape targets, effects, durations, and Start modes. Microsoft PowerPoint is the primary motion-validation target; other presentation apps can open the PPTX but may map individual animation effects differently.

Full guide → [Animations & Transitions](./animations.md)

---

## Written speaker notes

Ordinary generation includes per-slide written notes by default. You can ask for short talking points, a fuller script, or no notes. Open the **Notes** pane in PowerPoint to review and edit them, or use **Presenter View** when presenting. They do not appear on the slides.

---

## Self-running slideshows

Ask for a self-running PPTX and describe the pace you want, for example:
“Advance every eight seconds and loop for a kiosk.” For unattended playback,
use automatic rather than click-triggered animations and leave enough time for
each slide's effects and reading. Open the exported `.pptx` in PowerPoint
and run the slideshow to review the pacing.

Full guide → [Animations & Transitions](./animations.md#self-running-and-kiosk-playback)

---

## When something goes wrong

The [FAQ](./faq.md) is the living troubleshooting reference — continuously updated from real user reports. Quick pointers for the most common situations:

| Situation | First thing to try |
|---|---|
| The AI drifts or forgets a step | Ask it to re-read `skills/ppt-master/SKILL.md`, `skills/ppt-master/workflows/routing.md`, and the selected generation runtime. |
| Visual quality disappoints | Point to a specific slide and describe the change you want. Share a visual reference or enable optional AI image generation for custom artwork. |
| Text overflows or elements overlap | Re-run that page, or fix it in live preview; see the [FAQ](./faq.md). |
| No image-generation API key | Use the host's native image tool when available; otherwise zero-config web search still works. See the [FAQ](./faq.md). |
| Animations or some effects look off in another app | Microsoft PowerPoint is the primary motion-validation target. Keynote / WPS / LibreOffice can open the `.pptx`, but may remap or omit individual effects or Start semantics; validate motion-critical delivery in PowerPoint. |
| A long deck might blow the context window | Use Guided Mode with Spec Refinement (or open a fresh chat and say `resume execution projects/<project_name>`); details in the [FAQ](./faq.md). |

For model choice, cost, chart editability, template selection, and more, the [FAQ](./faq.md) is the place to look.
