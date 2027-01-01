# Agent Loop

`diagram-agent` replaces black-box "guess and draw" prompting with an auditable, evidence-grounded loop:

```text
Ingest & Triage (.pptx / .ppt / .pdf / images; filter watermarks, isolate diagram slides)
  ↓
Extract Evidence & Audit Health (native shapes, Visio, screenshots, typos, duplicates, highlights)
  ↓
Confidence Gate & Interactive Confirmation (choice dialogs where supported; expert recommendation first)
  ├── Continue (high confidence, zero ambiguity)
  ├── Clarify  (targeted 1–3 bounded questions)
  └── Block    (missing critical source information)
  ↓
Author Schema-Validated Diagram IR (unified visual primitives, optional multi-diagram split)
  ↓
Automated Lint (JSON Schema + low-false-positive geometry & readability checks)
  ↓
Deterministic Compile (Standalone SVG + Native Editable 16:9 PPTX; optional theme & Safe Area)
  ↓
Visual Inspection QA (render PNG preview & inspect layout, spacing, wrapping, crossings)
  ↓
Repair / Deliver
```

## Stage Details

### 1. Ingest & Triage
Read the raw input without prematurely guessing intent. Whole decks (`.pptx`, legacy `.ppt`, `.pdf`) or screenshot bundles pass through `diagram-agent ingest` (`tools/ingest_source.py`), which filters diagonal/confidential watermarks and separates diagram slides from non-diagram covers and text pages.

### 2. Extract Evidence & Audit Health
Record observable facts with provenance and confidence: native text, geometry, fill/stroke highlights, dashed/faint connectors, embedded Visio objects, surrounding slide context, and large UI screenshots. Surface concrete defects (typos, duplicate labels, orphaned shapes, ambiguous color emphasis) automatically.

### 3. Confidence Gate & Interactive Confirmation
Never silently rewrite author intent or hide typo fixes. When ambiguities, errors, or structural split options exist:
- Adopt the matching domain-expert persona and attach an explicit **recommendation + rationale** to every confirmation item.
- In Agent hosts with native choice-dialog UIs (e.g., Gemini `ask_question`, Claude Code `AskUserQuestion`, Codex/WorkBuddy), present bounded decisions as 1–3 concise multiple-choice questions; fall back to a numbered text checklist in CLI/text-only hosts.
- Saying "continue" after one slide only authorizes moving to evidence extraction and confirmation for the next slide—never skipping the confirmation gate.

### 4. Author Diagram IR
Translate confirmed structure and intent into a schema-validated `*.ir.json` file using the unified visual primitives (containers, swimlanes, cards, cylinders, pills, callout cards, legends, step badges, real UI `image_card` frames, and routed connectors). For long documents or overcrowded 2-in-1 slides, decompose into a cohesive multi-diagram set (`1 overview + N deep-dives`).

### 5. Automated Lint
Run `diagram-agent lint` (`tools/lint_diagram.py`) to verify JSON Schema compliance and catch out-of-bounds elements, peer node overlaps, text overflow, connector crossings through unrelated nodes, and `< 11px` font readability issues on wide canvases.

### 6. Deterministic Compile
Compile the validated Diagram IR via `diagram-agent render` into standalone SVG and/or native editable 16:9 PowerPoint (`.pptx`), applying the selected enterprise theme or WCAG-checked brand palette and optional Safe Area / reference template shell.

### 7. Visual Inspection QA & Repair
Render the output to PNG (`diagram-agent preview`) and visually inspect typography, wrapping, alignment, connector routing, and whitespace before delivery. If any visual defect appears, patch the Diagram IR or renderer, re-compile, and re-inspect until clean.
