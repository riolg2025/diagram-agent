# System Architecture

`diagram-agent` is a schema-centered, deterministic **Enterprise Diagram Engine** designed to run standalone or plug into external AI-PPT tools and coding Agents via its Unified CLI (`diagram-agent`) and local MCP Server (`diagram-agent-mcp`).

The stable core is not a specific LLM or prompt—it is the contract chain (`Evidence -> Confirmed Intent -> Diagram IR -> Deterministic Render & Lint`).

## High-Level 4-Layer Architecture

```text
External Callers (Humans / AI-PPT Tools / Claude Code / Cursor / Codex / Gemini CLI)
        |                                       |
        v                                       v
  Unified CLI (`diagram-agent --json`)    MCP Server (`diagram-agent-mcp`, stdio)
        \                                       /
         +------------------+------------------+
                            v
               Uniform Python API (`diagram_agent/api.py`)
                            |
  +-------------------------+-------------------------+
  | Layer 1: Multi-Format Ingress & Diagram Triage    |
  |   tools/ingest_source.py                          |
  |   tools/extract_ppt_evidence.py                   |
  |   (.pptx / .ppt / .pdf / images, watermark filter,|
  |    Visio OLE / faint connectors, diagram triage)  |
  +-------------------------+-------------------------+
                            |
  +-------------------------+-------------------------+
  | Layer 2: Evidence Grounding, Confirmation & IR    |
  |   schemas/ (evidence -> semantic -> intent -> IR) |
  |   skills/diagram-reconstruct/ & diagram-generate/ |
  |   (interactive choice-dialog confirmation gate)   |
  +-------------------------+-------------------------+
                            |
  +-------------------------+-------------------------+
  | Layer 3: Multi-Theme & Optional Safe-Area Adapter |
  |   renderers/themes.py, tools/theme_from_brand.py  |
  |   renderers/template_shell.py                     |
  |   (4 presets, WCAG brand derivation, optional     |
  |    reference chrome & 4:3 -> 16:9 Safe Area)      |
  +-------------------------+-------------------------+
                            |
  +-------------------------+-------------------------+
  | Layer 4: Deterministic Compilers, Linter & QA     |
  |   renderers/svg_renderer.py                       |
  |   renderers/pptx_renderer.py                      |
  |   tools/lint_diagram.py + preview rasterization   |
  |   (Standalone SVG + Native Editable 16:9 PPTX)    |
  +---------------------------------------------------+
```

## Layer Breakdown

### 1. Multi-Format Ingress & Diagram Triage
- `tools/ingest_source.py` normalizes `.pptx`, legacy `.ppt` (converted via headless LibreOffice), `.pdf`, and standalone images into one uniform per-page evidence stream.
- `tools/extract_ppt_evidence.py` extracts native PPTX shapes, geometry, colors, surrounding slide context, embedded Visio OLE objects, WMF/EMF graphics, faint/dashed connectors, and large screenshots.
- Automatically filters diagonal/tiled/confidential watermarks and triages each slide (`diagram_reconstruct` vs. `preserve_non_diagram`) so whole decks can be ingested while focusing strictly on diagram slides.

### 2. Schema Contracts & Reusable Agent Skills
- `schemas/` defines the stable JSON Schema contracts (`evidence`, `semantic`, `intent`, `question`, `diagram-ir`, `validation`) verified by `tools/validate-fixtures.py`.
- `skills/diagram-reconstruct/` and `skills/diagram-generate/` encode the domain-expert persona, interactive choice-dialog confirmation protocol, watermark-immunity rules, and multi-diagram decomposition workflow.

### 3. Brand Theming & Optional Safe-Area Adapter
- `renderers/themes.py` provides 4 built-in enterprise themes (`enterprise_blue`, `consult_minimal`, `industrial_teal`, `dark_exec`) and WCAG contrast-checked palette derivation from hex colors, brand Logo images, or reference PPTX headers (`tools/theme_from_brand.py`).
- `renderers/template_shell.py` provides an optional adapter for external AI-PPT tools or corporate decks: extracts edge chrome (title, banner, corner logo, footer) without requiring a formal Slide Master, computes the interior Safe Area, and adapts 4:3 -> 16:9 via edge-anchored repositioning without distorting logos.

### 4. Deterministic Compilers, Linting & Visual QA
- `renderers/svg_renderer.py` compiles Diagram IR into crisp, scalable SVG using unified visual primitives.
- `renderers/pptx_renderer.py` compiles the exact same Diagram IR into native editable 16:9 PowerPoint (`.pptx`) slides with real shapes, connectors, badges, legends, and embedded `image_card` screenshots, optically centered inside the target canvas or Safe Area.
- `tools/lint_diagram.py` runs low-false-positive, non-blocking checks for canvas bounds, node overlap, text overflow, connector crossings, and wide-canvas font readability (`< 11px`), followed by raster preview visual inspection (`diagram-agent preview`).

### 5. External Integration Surface
- `diagram_agent/api.py` wraps all 5 core capabilities (`ingest_source`, `derive_theme`, `lint_diagram`, `render_diagram`, `preview_diagram`) behind a consistent JSON envelope (`{"ok", "data", "warnings", "error"}`).
- `diagram_agent/cli.py` exposes `diagram-agent` with `--json` output and standard exit codes.
- `diagram_agent/mcp_server.py` implements a zero-extra-dependency MCP JSON-RPC 2.0 stdio server exposing 5 tools and 3 read-only resources, verified by `tools/test_v05_contract.py`.
