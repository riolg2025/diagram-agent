# diagram-agent

[English](README.md) | [中文说明](README_ZH.md)

**Evidence-Grounded Diagram Understanding & Compilation Agent.**

`diagram-agent` reads messy real-world diagrams (from PPTX slides or static screenshots) or structured text, extracts verifiable evidence, surfaces ambiguities and errors for human confirmation, and compiles them into clean, standardized, **AI-editable** architecture and flow diagrams.

## Core Philosophy

```text
Observe faithfully -> Infer explicitly -> Ask selectively -> Compile deterministically
```

Rather than guessing a redraw in one black-box step, the agent follows an auditable pipeline:

1. **Observe faithfully**: Extract native structure, layout geometry, styling cues, surrounding slide text, and visual evidence.
2. **Audit & surface issues**: Detect typos, duplicate nodes, orphan connectors, visual highlights, and embedded screenshots.
3. **Confirm before fixing**: Ask targeted questions whenever errors or author intent are ambiguous—never silently rewrite intent.
4. **Compile deterministically**: Emit a schema-validated Diagram IR and render crisp, publication-grade vector diagrams that remain easy for AI to modify later.

## Target Scenarios

1. **Legacy Diagram Reconstruction & Standardization (Active)**:
   Take inconsistent or hand-drawn PPT architecture, flow, topology, or swimlane diagrams (including static screenshots and embedded Visio objects), understand them faithfully, confirm fixes with the user, and output clean standalone SVG diagrams or native editable PowerPoint slides.
2. **Text / Document to Diagram (Active)**:
   Generate standardized single or multi-diagram sets directly from text descriptions or long design docs / whitepapers using the same Diagram IR and deterministic renderers.

## Confirmed Product Principles

- **Diagram-only scope**: Focus on reconstructing the diagram itself as a clean standalone asset; surrounding slide bullets and titles are treated as context evidence, not full-slide beautification.
- **No duplicate titles inside diagrams**: Slide titles stay in IR metadata for context and are not rendered inside the diagram by default (`--show-title` is opt-in), avoiding double titles when pasted back into presentations.
- **Unified visual building blocks**: Instead of rigid textbook diagram categories, all diagrams compose from unified primitives (cards, cylinders, pills, callout cards, legend boxes, step badges, layers/swimlanes with left vertical bands, image cards, connectors, icons, and annotations).
- **AI-editable IR + Native Editable `.pptx`**: Keep a clean, schema-validated Diagram IR as the single source of truth for reliable AI edits and crisp SVG output, and deterministically compile the exact same IR into native editable 16:9 PowerPoint (`.pptx`) slides for last-mile presentation tweaks.

## Showcase (Compiled from Real Enterprise Slides)

All examples below are validated against `schemas/diagram-ir.schema.json` and compiled deterministically by `renderers/svg_renderer.py`.

| Example | Source Challenge | Diagram IR | Preview |
| --- | --- | --- | --- |
| **Platform Product Architecture** | Multi-layer matrix, bracketed portal groups, overlapping labels | [easyops-platform-architecture.ir.json](examples/easyops-platform-architecture.ir.json) | ![Platform Architecture](docs/assets/easyops-platform-architecture.svg) |
| **CMDB Functional Architecture** | In-group visual emphasis (`应用管理`), duplicated & misspelled labels | [cmdb-functional-architecture.ir.json](examples/cmdb-functional-architecture.ir.json) | ![CMDB Functional](docs/assets/cmdb-functional-architecture.svg) |
| **CMDB Model Design** | Pure static screenshot (38% slide area), spaghetti cross-lines | [cmdb-model-design.ir.json](examples/cmdb-model-design.ir.json) | ![CMDB Model](docs/assets/cmdb-model-design.svg) |
| **Hyperconverged Monitoring** | 4-tier layered matrix, color normalization (amber/neon-green -> blue-slate), CJK wrap fix | [hyperconverged-monitoring-architecture.ir.json](examples/hyperconverged-monitoring-architecture.ir.json) | ![Hyperconverged Monitoring](docs/assets/hyperconverged-monitoring-architecture.svg) |
| **Agent Deployment Topology** | Split from a crowded 2-in-1 slide into an independent network topology | [agent-deployment-topology.ir.json](examples/agent-deployment-topology.ir.json) | ![Agent Topology](docs/assets/agent-deployment-topology.svg) |
| **Automation Engine Architecture** | Split 4-layer engine with decision diamonds, parallel flows, and group buses | [automation-engine-architecture.ir.json](examples/automation-engine-architecture.ir.json) | ![Automation Engine](docs/assets/automation-engine-architecture.svg) |
| **DevOps CI/CD Flow** | Duplicate nodes, orphan icon, mixed flow and UI screenshots | [devops-cicd-flow.ir.json](examples/devops-cicd-flow.ir.json) | ![DevOps CI/CD](docs/assets/devops-cicd-flow.svg) |
| **diagram-agent Product Architecture** | Text-to-diagram pilot: dual core highlight, shipped vs. planned shells | [diagram-agent-architecture.ir.json](examples/diagram-agent-architecture.ir.json) | ![diagram-agent Architecture](docs/assets/diagram-agent-architecture.svg) |
| **Elevo Functional Architecture (1/3)** | Long whitepaper -> multi-diagram set: customer-facing overview | [elevo-functional-architecture.ir.json](examples/elevo-functional-architecture.ir.json) | ![Elevo Overview](docs/assets/elevo-functional-architecture.svg) |
| **Elevo AI Coding Engineering Loop (2/3)** | Team pain points, 5-step SDD loop, independent QA & Harness | [elevo-ai-coding-loop.ir.json](examples/elevo-ai-coding-loop.ir.json) | ![Elevo AI Coding Loop](docs/assets/elevo-ai-coding-loop.svg) |
| **Elevo Deployment & Ecosystem (3/3)** | Containerized runtime, ports, plugins, MCP & offline RoXillo mirror | [elevo-deployment-ecosystem.ir.json](examples/elevo-deployment-ecosystem.ir.json) | ![Elevo Deployment](docs/assets/elevo-deployment-ecosystem.svg) |

## Quick Start

### 1. Setup

```bash
python3 -m venv .venv
.venv/bin/pip install jsonschema python-pptx pillow
```

### 2. Validate All Schemas & Fixtures

```bash
.venv/bin/python tools/validate-fixtures.py
```

### 3. Extract PPTX Evidence & Run Diagram Health Check

```bash
.venv/bin/python tools/extract_ppt_evidence.py path/to/deck.pptx -o tmp/evidence.json
```

Outputs schema-validated evidence (`schemas/evidence.schema.json`) and automatically flags typos, duplicate labels, isolated shapes, in-group highlights, Visio OLE objects, faint/dashed connectors, and large embedded screenshots.

### 4. Run Geometry & Readability Linter

```bash
.venv/bin/python tools/lint_diagram.py examples/cmdb-functional-architecture.ir.json
```

Runs low-false-positive non-blocking checks for out-of-bounds elements, node overlaps, text overflow, connector crossings, and wide-canvas font readability (`< 11px`).

### 5. Render to SVG and/or Native Editable PowerPoint (`.pptx`)

```bash
# Crisp vector SVG
.venv/bin/python renderers/svg_renderer.py examples/cmdb-functional-architecture.ir.json -o dist/cmdb-functional-architecture.svg

# Native editable 16:9 PowerPoint (pass 1 or multiple IR files; each becomes a slide)
.venv/bin/python renderers/pptx_renderer.py examples/cmdb-model-design.ir.json examples/automation-engine-architecture.ir.json -o dist/architecture-deck.pptx
```

Add `--show-title` only if you want the metadata title rendered inside the canvas, and `--width / --height` when rendering custom wide canvases.

## Project Structure

```text
.
├── README.md
├── README_ZH.md
├── CONTRIBUTING.md
├── LICENSE
├── docs/
│   ├── architecture.md
│   ├── agent-loop.md
│   ├── benchmark.md
│   ├── concepts.md
│   ├── confidence-gate.md
│   ├── evidence-grounding.md
│   ├── product-decisions.md
│   ├── v0.4-roadmap.md
│   ├── v0.5-roadmap.md
│   ├── integration-guide.md     # Unified CLI & MCP Server setup for external AI-PPT & Agent hosts
│   └── assets/                  # Rendered SVG previews for showcase
├── diagram_agent/
│   ├── api.py                   # Stable JSON-serializable Python API (5 core capabilities)
│   ├── cli.py                   # Unified CLI (`diagram-agent` with --json envelope)
│   └── mcp_server.py            # Zero-extra-dependency MCP JSON-RPC 2.0 stdio server
├── schemas/                     # Stable JSON Schema contracts (evidence -> IR -> validation)
├── tools/
│   ├── ingest_source.py         # Unified ingress (.pptx / legacy .ppt / .pdf / images) & diagram triage
│   ├── extract_ppt_evidence.py  # PPTX/Visio evidence extractor, watermark filter & diagram health checker
│   ├── theme_from_brand.py      # Brand color extraction (Logo / PPTX / hex) & safe palette generator
│   ├── lint_diagram.py          # Low-false-positive geometry & readability linter
│   ├── test_v05_contract.py     # End-to-end CLI & MCP contract test suite
│   └── validate-fixtures.py     # Schema validation harness
├── renderers/
│   ├── themes.py                # 4 enterprise themes + WCAG-checked brand palette derivation
│   ├── template_shell.py        # Optional reference-shell & Safe Area adapter for external templates
│   ├── svg_renderer.py          # Deterministic multi-theme SVG renderer
│   └── pptx_renderer.py         # Deterministic native editable 16:9 PowerPoint (.pptx) diagram exporter
├── examples/                    # Real-world validated Diagram IR examples
├── knowledge/
├── skills/
│   ├── diagram-reconstruct/     # Scenario 1 Skill: PPTX/PDF/screenshot -> clean SVG + editable PPTX
│   └── diagram-generate/        # Scenario 2 Skill: text/long doc -> single or multi-diagram set
└── benchmark/
```

## Current Status

- **V0.1 Spec**: Completed — core concepts, agent loop, confidence gate, and 7 draft JSON Schemas.
- **V0.2 Working Skill & Engine**: Completed — PPTX evidence extractor, deterministic SVG renderer, 11 real-world enterprise showcase diagrams, and reusable Agent Skills (`diagram-reconstruct` & `diagram-generate`).
- **V0.3 Rich Primitives, Geometry Linter & Native Editable PPTX**: Completed — expanded visual building blocks, Visio OLE / faint connector / WMF-EMF extraction, low-false-positive geometry linter (`tools/lint_diagram.py`), and native editable 16:9 `.pptx` exporter (`renderers/pptx_renderer.py`).
- **V0.4 Multi-Theme Engine, Multi-Format Ingress & Template Integration**: Completed — 4 enterprise themes + WCAG-checked brand palette derivation (`renderers/themes.py`, `tools/theme_from_brand.py`), optional Safe-Area & reference-shell adapter (`renderers/template_shell.py`), unified multi-format ingress (`tools/ingest_source.py` for `.pptx`/`.ppt`/`.pdf`/images), automated watermark filtering, and diagram-slide triage.
- **V0.5 Standard External Integration Interface (Active — Shipped)**:
  - Installable package (`pyproject.toml`) exposing `diagram-agent` (Unified CLI with `--json` envelope) and `diagram-agent-mcp` (zero-extra-dependency MCP JSON-RPC 2.0 stdio server)
  - 5 standard external tools (`diagram_ingest`, `diagram_derive_theme`, `diagram_lint`, `diagram_render`, `diagram_preview`) + 3 read-only MCP resources + automated contract test suite (`tools/test_v05_contract.py`)
  - Ready-to-paste integration guide for Claude Code, Cursor, Codex, Gemini CLI, and external AI-PPT pipelines: [docs/integration-guide.md](docs/integration-guide.md)
