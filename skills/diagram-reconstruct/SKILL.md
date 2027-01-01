---
name: diagram-reconstruct
description: Evidence-grounded reconstruction and standardization of messy PPTX or screenshot-based architecture, flow, topology, and swimlane diagrams into clean, AI-editable Diagram IR and publication-grade SVG/PNG outputs. Use when a user provides a PPTX slide or diagram image to clean up, standardize, fix, or redraw.
---

# Diagram Reconstruction Skill (`diagram-reconstruct`)

Reconstruct real-world enterprise diagrams from PPTX files or static screenshots into clean, standardized, AI-editable diagrams using `diagram-agent`'s evidence-grounded pipeline:

```text
Observe faithfully -> Audit & confirm -> Author Diagram IR -> Compile SVG -> Visual QA -> Deliver
```

## Non-Negotiable Product Rules

1. **Diagram-Only Scope**: Redraw only the diagram itself as a clean standalone image. Use surrounding slide titles, bullets, and captions strictly as context evidence—do not redesign the full slide.
2. **No Slide Title Inside Canvas by Default**: Store the slide/diagram title in Diagram IR metadata (`"title"`), and keep `--show-title` OFF unless the user explicitly asks to render a title inside the diagram.
3. **Mandatory Confirmation Gate (Never Skip on "Continue")**: Never silently fix typos, add explanatory annotations, resolve duplicated labels/orphan arrows, adjust ambiguous visual highlights, or split overloaded slides. Even when the user says "continue" / "next page" after approving a prior diagram, **always stop at Step 2**, present your domain-expert recommendations with rationale, and wait for explicit approval before generating the next diagram.
4. **Unified Visual Building Blocks**: Do not force diagrams into rigid textbook categories. Compose every diagram from unified primitives (layers, containers, dashed zones, brackets, cards, diamonds, circles, icons, and routed connectors) using the Enterprise Blue-Slate visual system.
5. **Mandatory Visual Inspection Gate**: Schema validation alone cannot catch text wrapping or connector-label overlaps. Always render the compiled SVG to a raster preview (PNG) and visually inspect it before delivering to the user.

## Execution Workflow

### Step 1: Extract Evidence & Inspect the Original
- If the input is a `.pptx` file, run the automated extractor & health checker:
  ```bash
  .venv/bin/python tools/extract_ppt_evidence.py <input.pptx> -o tmp/evidence.json
  ```
- Inspect the health report for the target slide(s): typos, duplicate text, isolated/orphan shapes, in-group color highlights, and large embedded static screenshots.
- Visually inspect the original slide (render via LibreOffice -> PDF -> PNG, or inspect the extracted screenshot directly) so layout intent, visual hierarchy, and non-native arrows are faithfully observed.
- **Verify Faint & Overlapping Connectors**: Never silently drop faint, dashed, or text-crossing lines as visual noise. Always inspect their exact start/end anchors in the source file (XML/vector/OLE) first, verify their business meaning, and confirm at Step 2 whether to keep, reroute, or remove them.
- **Preserve Real Product Screenshots by Default**: Embedded real product UI screenshots serve as customer credibility and proof. Default to cleanly cropping and framing them inside unified rounded cards; only replace them with vector wireframes after explicit user confirmation.
- **Respect Coupled Multi-Panel Units**: Before proposing to split a slide into multiple diagrams, verify whether the panels are linked by shared narrative arrows or progression logic (e.g., 3 pillars of one topic). Keep coupled panels together and align them in a clear reading order.
- **Projected Readability & Variable-Width Layout**: For dense matrices or wide blueprints, check whether body labels remain legible at standard 16:9 viewing scale. Flag tiny fonts at Step 2 and offer a **variable-width compact layout** (narrow sparse columns, widen dense columns, tighten padding, raise font size) or a natural business-seam split.

### Step 2: Audit & Confirm with the User
- Summarize your understanding of the diagram structure briefly and list **only genuine issues or ambiguities** (typically 1–4 numbered items):
  - Typos or inconsistent naming (e.g., `APIGateway` vs `API Gateway`, `Commad service` -> `Command Service`).
  - Duplicate nodes, orphan arrows, or stray icons.
  - Ambiguous color highlights (confirm which nodes are core emphasis).
  - Overloaded slides containing two independent diagrams (propose splitting into two standalone diagrams).
  - Visual normalization (e.g., consolidating spaghetti cross-lines into group buses, converging loud primary colors into Enterprise Blue-Slate).
- **Adopt the matching domain-expert persona** (e.g., IT operations architect, DevOps engineer, pre-sales lead) and attach **your recommended choice + concise rationale** to every confirmation item—never dump blank multiple-choice questions on the user.
- **Prefer Interactive Choice Dialogs**: When the Agent host provides a structured choice-dialog tool (e.g., `ask_question`, `AskUserQuestion`, or equivalent UI prompt), **prefer presenting 1–3 bounded confirmation decisions via the choice dialog** (listing your expert recommendation as Option 1 with brief rationale, and batching minor typo/naming fixes into 1 confirmation item so users never miss a question). Automatically fall back to a concise numbered text checklist in CLI/text-only hosts.
- **Watermark Immunity (Do Not Remove, Never Get Polluted)**: Ignore diagonal, low-opacity, tiled, or confidential/employee-ID watermark text and shapes in PPTX, PDF, or screenshots—never treat them as diagram nodes, duplicate-label errors, or brand color samples. When preserving real product UI screenshots inside `image_card`, keep the screenshot as-is without attempting watermark removal.
- **Stop and wait** for user confirmation before authoring the Diagram IR. (Skip only if zero issues or ambiguities exist and the user explicitly requested direct execution.)

### Step 3: Author & Validate Diagram IR
- Consult `references/visual-primitives.md` for all supported container variants, node variants, shapes, icons, and connector kinds.
- Write the structured Diagram IR to `examples/<diagram-slug>.ir.json` conforming to `schemas/diagram-ir.schema.json`.
- Layout hygiene checklist:
  - Keep generous margins (`x >= 44`, `y >= 32`) and consistent card gaps (`12–20px`).
  - Size cards wide enough to prevent awkward single-character line wraps (especially for CJK subtitles).
  - Route orthogonal `polyline` connectors cleanly around container titles and label pills; never let a line pass through text or put stray arrowheads at T-junctions (`bidirectional: false` on branch legs).
- Validate against the official schema harness:
  ```bash
  .venv/bin/python tools/validate-fixtures.py
  ```

### Step 4: Compile Deterministic SVG (and Optional Editable PPTX) & Review Lint Hints
```bash
.venv/bin/python renderers/svg_renderer.py examples/<diagram-slug>.ir.json -o dist/<diagram-slug>.svg
# Optional: export the exact same Diagram IR as a native editable 16:9 PowerPoint slide
.venv/bin/python renderers/pptx_renderer.py examples/<diagram-slug>.ir.json -o dist/<diagram-slug>.pptx

# Optional theming (works identically on both svg_renderer.py and pptx_renderer.py):
#   --theme enterprise_blue | consult_minimal | industrial_teal | dark_exec
#   --brand-color "#C8102E"        (auto-derives a contrast-safe enterprise palette)
#   --brand-logo path/to/logo.png  (extracts dominant brand colors from a Logo)
#   --theme-file path/to/theme.json (generated via tools/theme_from_brand.py)
```
- Pass `--width <px>` if the layout requires a custom width (default `1600`); height auto-computes from the bottom-most element.
- Only pass `--show-title` if the user explicitly requested an in-diagram title.
- Review any non-blocking `[lint:*]` or `[readability]` warnings emitted to stderr (or run `.venv/bin/python tools/lint_diagram.py examples/<diagram-slug>.ir.json`) to spot obvious overlaps, overflows, or connector crossings early.

### Step 5: Render Preview & Mandatory Visual QA
- Convert `dist/<diagram-slug>.svg` to a high-resolution PNG (`dist/<diagram-slug>.png`) and inspect the image visually.
- Check specifically for:
  1. Zero connector-over-text or connector-over-pill overlaps.
  2. Zero clipped text or awkward single-character wraps.
  3. Clear visual hierarchy matching user-confirmed core emphasis.
  4. Accurate labels reflecting every confirmed fix.
- If any defect is spotted, fix the IR coordinates/styles, re-compile, and re-inspect until clean.

### Step 6: Deliver
- Present the verified PNG preview and provide links/paths to both the PNG and SVG outputs.
- Briefly list the confirmed fixes applied (in plain language) and ask if any micro-adjustments are needed before committing.
