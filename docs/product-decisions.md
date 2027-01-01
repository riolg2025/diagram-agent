# Product Decisions & Design Principles

This document records the product boundaries, workflow rules, and visual design standards validated through real-world enterprise slide reconstruction.

## 1. Two-Stage Product Scope

1. **Stage 1 (Primary MVP) — Legacy Diagram Reconstruction & Standardization**
   - Input: Existing PPTX slides containing messy, inconsistent, or screenshot-based architecture, flow, topology, or swimlane diagrams.
   - Output: Clean, standardized, visually coherent standalone diagrams backed by an AI-editable Diagram IR.
2. **Stage 2 — Text / Document to Diagram**
   - Input: Plain-text descriptions, product specs, or technical design docs.
   - Output: Standardized diagrams generated via the same Diagram IR and deterministic renderer.

## 2. Confirmed Product Boundaries

### Diagram-Only Focus (No Full-Slide Beautification)
- The agent focuses strictly on understanding and redrawing the **diagram itself** as a standalone image.
- Surrounding slide text (titles, bullet points, callouts, footers) is extracted and used as **context evidence** to disambiguate intent, not redesigned into a full slide layout.

### No Slide Title Inside Rendered Diagrams by Default
- Presentation slides almost always already have a page title. Rendering the title inside the diagram creates visual duplication when the user pastes the new image back into their deck.
- Rule: Keep the title in Diagram IR metadata (`title`) for context and indexing, and default `show_title=False` in the renderer (opt-in via `--show-title`).

### Confirm Before Fixing Errors or Ambiguities
- Real-world diagrams frequently contain typos (e.g., `APIGateway`, `Commad service`, `资源分类管理管理`), duplicate nodes, orphan arrows, or ambiguous color highlights.
- Rule: Never silently alter author intent or hide fixes. Always surface detected issues and confirm with the user before compiling the final diagram.

### Split Overloaded Slides When Appropriate
- When a single slide packs two logically independent diagrams (e.g., a network deployment topology + an internal 4-layer execution engine), offer to split them into two clean, focused diagrams rather than cramping them onto one canvas.

## 3. Architecture & Visual System Decisions

### Unified Visual Building Blocks Over Rigid Diagram Types
- Real enterprise diagrams rarely fit cleanly into textbook categories (e.g., "pure flowchart" vs. "pure layered architecture").
- Rule: Represent every diagram with unified visual primitives—nodes (standard, core focus, sub-card, tech tile, diamond, circle, cylinder, pill, callout card, legend box, image card, step badge), containers (layers, dashed zones, slate/teal bands, left vertical phase bands, bracket groups), connectors (polylines, bidirectional/dashed/bus lines, span bars, styled labeled pills), icons, and annotations.

### Dual Output: AI-Editable IR + Native Editable `.pptx`
- Keep a clean, schema-validated Diagram IR (`*.ir.json`) as the single source of truth for reliable AI-driven structural edits and deterministic SVG rendering (`renderers/svg_renderer.py`).
- Starting in V0.3, compile the exact same Diagram IR deterministically into native editable 16:9 PowerPoint decks (`renderers/pptx_renderer.py`) with native shapes, connectors, badges, legends, and embedded screenshots so users can also perform last-mile manual tweaks directly in PowerPoint or Keynote.
- Visual baseline: **Enterprise Blue-Slate** palette with clear visual hierarchy (`core_focus` deep blue for primary emphasis, teal/indigo/slate accents for secondary tiers, generous whitespace, and strict non-overlapping connector routing).

### Preserve Real UI Screenshots & Native Highlights
- When a source slide embeds real product UI screenshots or overlays native callout/highlight frames (e.g., red highlight boxes) on top of them, preserve the real screenshot inside an `image_card` and carry over the highlight overlays faithfully rather than inventing fake UI mockups.

### Low-False-Positive Automated Geometry Linting
- Run `tools/lint_diagram.py` (checking canvas bounds, node overlap, text overflow, connector crossings, and `< 11px` readability on wide canvases) before visual QA. Warnings are non-blocking and calibrated for zero false positives on clean showcase layouts.

### Mandatory Visual Inspection Gate
- Schema validation alone cannot catch label/connector overlaps or cramped typography.
- Every newly compiled diagram must be rendered to a raster preview and visually inspected before delivery.

### Adopt Domain-Expert Persona & Give Opinionated Recommendations
- When reading a PPT, screenshot, or document from a specific domain, the agent should adopt the matching domain-expert persona (e.g., pre-sales architect, engineering lead, SRE) and attach an explicit **recommendation + rationale** to every confirmation point rather than dumping blank multiple-choice questions on the user.

### Multi-Diagram Decomposition for Long Documents
- Never blindly compress a multi-chapter document (such as a product whitepaper) into a single overcrowded diagram.
- Propose a cohesive **multi-diagram set** (`1 overview + N focused deep-dives`), explaining each diagram's target audience and distinct story before drawing.

### Never Skip the Confirmation Gate on "Continue"
- Saying "continue" or "next slide" after accepting a previous diagram only authorizes moving to **evidence extraction and the confirmation checklist** for the next diagram—never jumping straight to drawing.
- Any typo fix, added Chinese/English subtitle, semantic assumption, or layout restructuring must still be surfaced with a domain-expert recommendation and approved by the user before rendering.

## 4. V0.4 Validated Scope Decisions

### Ingest Whole Documents, Reconstruct Diagrams Only (No Full-Deck Conversion)
- Users may feed an entire multi-slide `.pptx`, legacy `.ppt`, `.pdf`, or screenshot bundle into `tools/ingest_source.py` so they never have to manually screenshot diagram pages.
- However, `diagram-agent` **does not** own full-deck conversion or beautification of covers, directories, and text slides. Real-world deck testing confirmed that preserving plain legacy text slides beside publication-grade diagrams lowers perceived quality, while competing on general slide layout design dilutes the core diagram moat.
- Default output for multi-slide inputs is strictly the reconstructed diagrams: standalone SVGs and/or a **diagram-only native editable 16:9 `.pptx` pack** (plus optional `--template` / `--safe-area` parameters when invoked by external AI-PPT tools or corporate templates).

### Watermark Immunity Without Watermark Removal
- Automatically detect and ignore diagonal, tiled, or confidential watermarks during text/node extraction, duplicate checks, chrome detection, and brand color sampling.
- Never attempt to erase watermarks from preserved real product screenshots (`image_card`).

### Prefer Interactive Choice Dialogs for Confirmation
- In Agent hosts with native choice-dialog UIs, present bounded confirmation items (1–3 concise questions, expert recommendation first) as structured multiple-choice dialogs so users do not miss questions in long text replies; fall back to a numbered text checklist in CLI/text-only hosts.
