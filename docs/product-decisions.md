# Product Decisions & Design Principles

This document is the single source of truth for `diagram-agent`'s confirmed product boundaries, interaction rules, and visual engineering standards.

## 1. Product Scope & Boundaries

### Specialized Diagram Engine Only (No Full-Deck Conversion)
- `diagram-agent` focuses strictly on understanding, auditing, and compiling **complex diagrams** (architecture matrices, swimlanes, topologies, embedded Visio objects, and UI-screenshot flows).
- Users may feed an entire multi-slide `.pptx`, legacy `.ppt`, `.pdf`, or screenshot bundle into `diagram-agent ingest` so they never have to manually screenshot diagram pages.
- However, `diagram-agent` **does not** own full-deck conversion or beautification of covers, directories, and text slides. Real-world deck testing confirmed that preserving plain legacy text slides beside publication-grade diagrams lowers perceived quality, while competing on general slide layout design dilutes the core diagram moat.
- Default deliverables are standalone SVGs and/or a **diagram-only native editable 16:9 `.pptx` pack**, plus standard CLI/MCP interfaces (`--theme`, `--template`, `--safe-area`) for seamless integration into external AI-PPT tools and corporate templates.

### Two Core Workflows
1. **Legacy Diagram Reconstruction (`skills/diagram-reconstruct/`)**: Reconstruct messy PPT/PDF/screenshot diagrams faithfully after confirming fixes and intent with the user.
2. **Text / Document to Diagram (`skills/diagram-generate/`)**: Plan and compile single or multi-diagram sets directly from plain-text requirements or long technical whitepapers.

### No Duplicate Slide Titles Inside Diagrams by Default
- Presentation slides almost always already have a page title. Keep the title in Diagram IR metadata (`title`) for context and indexing, and default `show_title=False` (opt-in via `--show-title`) to avoid double titles when inserted into decks.

## 2. Evidence, Watermarks & Confirmation Protocol

### Confirm Before Fixing Errors or Ambiguities
- Never silently alter author intent or hide typo fixes (e.g., `APIGateway`, `Commad service`, `资源分类管理管理`), duplicate nodes, orphan arrows, or ambiguous color highlights. Always surface detected issues and confirm with the user before compiling.

### Prefer Interactive Choice Dialogs for Confirmation
- In Agent hosts with native choice-dialog UIs, present bounded confirmation items (1–3 concise questions, expert recommendation listed first with rationale) as structured multiple-choice dialogs so users do not miss questions in long text replies; fall back to a numbered text checklist in CLI/text-only hosts.

### Adopt Domain-Expert Persona & Give Opinionated Recommendations
- Adopt the matching domain-expert persona (e.g., pre-sales architect, engineering lead, SRE) and attach an explicit recommendation and rationale to every confirmation point rather than dumping blank choices on the user.

### Never Skip the Confirmation Gate on "Continue"
- Saying "continue" or "next slide" after accepting a previous diagram only authorizes moving to **evidence extraction and the confirmation checklist** for the next diagram—never jumping straight to drawing.

### Watermark Immunity Without Watermark Removal
- Automatically detect and ignore diagonal, tiled, or confidential watermarks during text/node extraction, duplicate checks, chrome detection, and brand color sampling.
- Never attempt to erase watermarks from preserved real product screenshots (`image_card`).

### Split Overloaded Slides & Long Documents Cleanly
- When a single slide packs two logically independent diagrams (e.g., a deployment topology + an internal execution engine), offer to split them into two focused diagrams rather than cramping them onto one canvas.
- For long documents (such as product whitepapers), propose a cohesive **multi-diagram set** (`1 overview + N focused deep-dives`), clarifying each diagram's target audience before drawing.

## 3. Visual System, Dual Output & Quality Gates

### Unified Visual Primitives Over Rigid Diagram Types
- Real enterprise diagrams rarely fit cleanly into textbook categories. Compose every diagram from unified building blocks: nodes (standard, core focus, sub-card, tech tile, diamond, circle, cylinder, pill, callout card, legend box, image card, step badge), containers (layers, dashed zones, slate/teal bands, left vertical phase bands, bracket groups), connectors (polylines, bidirectional/dashed/bus lines, span bars, styled labeled pills), icons, and annotations.

### Multi-Theme Engine & Safe Brand Palette Derivation
- Provide 4 built-in enterprise themes (`enterprise_blue`, `consult_minimal`, `industrial_teal`, `dark_exec`) shared across SVG and PPTX renderers.
- When deriving custom themes from a brand Logo, PPTX header, or hex color, never flood the diagram with raw high-saturation brand colors—derive a WCAG contrast-checked palette (deepened primary accent, soft low-saturation tints, high-contrast neutral text/borders).

### Dual Output: AI-Editable IR + Native Editable `.pptx`
- Keep schema-validated Diagram IR (`*.ir.json`) as the single source of truth for reliable AI-driven edits and deterministic SVG output (`renderers/svg_renderer.py`).
- Compile the exact same Diagram IR deterministically into native editable 16:9 PowerPoint slides (`renderers/pptx_renderer.py`) for last-mile presentation tweaks and external AI-PPT tool integration.

### Preserve Real UI Screenshots & Native Highlights
- When a source slide embeds real product UI screenshots or overlays native callout/highlight frames on top of them, preserve the real screenshot inside an `image_card` and carry over the highlight overlays faithfully rather than inventing fake UI mockups.

### Low-False-Positive Linting & Mandatory Visual QA
- Run `diagram-agent lint` (`tools/lint_diagram.py`) before visual QA to catch bounds, overlap, overflow, connector-crossing, and readability issues with minimal false positives.
- Schema validation and linting alone cannot catch subtle typography or spacing flaws: every newly compiled diagram must be rendered to a raster preview (`diagram-agent preview`) and visually inspected before delivery.
