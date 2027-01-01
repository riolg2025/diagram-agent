---
name: diagram-generate
description: Generate clean, standardized, AI-editable architecture, workflow, topology, and deployment diagrams directly from plain text or long technical/product documents. Adopts the matching domain-expert persona, proposes multi-diagram decomposition for complex documents, gives opinionated recommendations with rationale before drawing, compiles Diagram IR to deterministic SVG/PNG, and runs mandatory visual QA.
---

# Diagram Generation Skill (`diagram-generate`)

Generate publication-grade diagrams from text descriptions, specs, or multi-chapter documents using `diagram-agent`'s evidence-grounded pipeline:

```text
Read faithfully -> Adopt domain expert -> Propose diagram set & opinionated choices -> Author Diagram IR -> Compile SVG -> Visual QA -> Deliver
```

## Non-Negotiable Product Rules

1. **Adopt the Matching Domain-Expert Persona**: Before proposing any diagram, identify the document's domain and target audience (e.g., customer-facing pre-sales architect for a whitepaper, SRE/infra architect for a deployment spec, engineering lead for an AI coding workflow). Think and curate from that expert perspective.
2. **Never Blindly Compress Long Docs Into One Wall of Text**: When an input spans multiple distinct concerns (e.g., platform overview, engineering workflow, plugin ecosystem, deployment topology), proactively propose a **multi-diagram set** (`1 overview + N focused deep-dives`), stating the audience and story of each diagram.
3. **Mandatory Confirmation Gate & Recommendations With Rationale**: Never skip the confirmation gate before generating a diagram—even when the user says "continue" or "next". Every decision point MUST include your explicit expert recommendation and brief business/technical reasoning so the user can simply approve or override; never dump open-ended blank choices back on the user.
4. **Diagram-Only & No Duplicate Title by Default**: Store the diagram title in IR metadata (`"title"`) and keep `--show-title` OFF unless explicitly requested, making every diagram drop-in ready for PPT decks and docs.
5. **Strict Fidelity**: Only draw components, formulas, ports, and claims grounded in the source document or confirmed by the user. Never fabricate metrics or architecture tiers.
6. **Mandatory Visual Inspection Gate**: Always render the compiled SVG to PNG and inspect it visually before delivering.

## Execution Workflow

### Step 1: Read & Synthesize
- Read the full source text/document.
- Identify: (a) target audience, (b) language preference (monolingual vs. bilingual key terms), (c) primary value proposition / differentiator, and (d) distinct architectural viewpoints present in the document.

### Step 2: Propose Diagram Set & Opinionated Decisions
- Present a concise, scannable proposal:
  - **Recommended diagram set**: 1 diagram (focused short input) or 2–4 complementary diagrams (long multi-chapter doc), with a 1-line purpose and audience for each.
  - **Key exclusions**: Explicitly mention low-value details deliberately omitted (e.g., keeping ports/DB names out of a customer-facing overview).
  - **1–3 confirmation points**, each formatted with **your recommended choice + concise rationale**.
- **Prefer Interactive Choice Dialogs**: When the Agent host provides a structured choice-dialog tool (e.g., `ask_question`, `AskUserQuestion`, or equivalent UI prompt), **prefer presenting bounded confirmation decisions via the choice dialog** (expert recommendation as Option 1 with brief rationale) so users never miss a question; fall back to a concise numbered text checklist in CLI/text-only hosts.
- **Stop and wait** for user approval before authoring Diagram IR.

### Step 3: Author & Validate Diagram IR
- Reuse the visual primitives guide at `../diagram-reconstruct/references/visual-primitives.md`.
- Save each diagram IR to `examples/<diagram-slug>.ir.json` conforming to `schemas/diagram-ir.schema.json`.
- Layout hygiene checklist:
  - Generous outer margins (`x >= 44`, `y >= 32`) and balanced symmetry.
  - Use `core_focus` + short `badge` sparingly to highlight the agreed core differentiator(s).
  - Use `dashed_zone` clearly marked as planned/future when illustrating roadmap items alongside shipped features.
  - Route orthogonal connectors cleanly around cards, outer focus rings, and text labels.
- Validate all fixtures:
  ```bash
  .venv/bin/python tools/validate-fixtures.py
  ```

### Step 4: Compile Deterministic SVG (and Optional Editable PPTX)
```bash
.venv/bin/python renderers/svg_renderer.py examples/<diagram-slug>.ir.json -o dist/<diagram-slug>.svg
# Optional: export single or multi-diagram sets into one editable 16:9 PowerPoint deck
.venv/bin/python renderers/pptx_renderer.py examples/<diagram-1>.ir.json examples/<diagram-2>.ir.json -o dist/<deck-slug>.pptx

# Optional theming (works identically on both svg_renderer.py and pptx_renderer.py):
#   --theme enterprise_blue | consult_minimal | industrial_teal | dark_exec
#   --brand-color "#C8102E"        (auto-derives a contrast-safe enterprise palette)
#   --brand-logo path/to/logo.png  (extracts dominant brand colors from a Logo)
#   --theme-file path/to/theme.json (generated via tools/theme_from_brand.py)
```

### Step 5: Render Preview & Mandatory Visual QA
- Convert each SVG to high-res PNG (`dist/<diagram-slug>.png`) and inspect visually for:
  1. Zero text/line overlaps, zero truncation, zero awkward single-character wraps.
  2. Crisp visual hierarchy honoring the confirmed core emphasis.
  3. Complete fidelity to source terminology and language preference.
- Fix any defect in the IR, re-compile, and re-inspect before delivering.

### Step 6: Deliver
- Present the verified PNG preview(s) alongside clickable links to both PNG and SVG outputs.
- Briefly summarize each diagram's audience/role (for multi-diagram sets) and ask if any tweaks are needed before committing.
