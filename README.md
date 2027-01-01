# diagram-agent

[English](README.md) | [中文说明](README_ZH.md)

**Evidence-Grounded Enterprise Diagram Engine (Unified CLI + MCP Server).**

`diagram-agent` is a specialized diagram understanding, auditing, and deterministic compilation engine for complex enterprise diagrams (architecture matrices, swimlanes, topologies, embedded Visio objects, and UI-screenshot flows).

It can be used standalone or plugged into external AI-PPT tools and coding Agents (Claude Code, Cursor, Codex, Gemini CLI, WorkBuddy) via its **Unified JSON CLI (`diagram-agent`)** or **zero-extra-dependency MCP Server (`diagram-agent-mcp`)**.

## Positioning: Diagrams Only, Done Right

General-purpose AI PPT tools already handle covers, outlines, and bullet layouts well, but consistently break down on dense technical diagrams. `diagram-agent` stays strictly focused on that hardest piece:

- **Ingests whole documents, reconstructs diagrams only**: Feed an entire `.pptx`, legacy `.ppt`, `.pdf`, or screenshot bundle—watermarks are automatically filtered and non-diagram slides are triaged out so you never have to screenshot slides manually.
- **Never owns generic slide beautification**: Does not redesign covers, directories, or text slides. Instead, outputs crisp standalone SVGs and **diagram-only native editable 16:9 PowerPoint (`.pptx`)** slides, with optional brand theme and Safe-Area fitting for seamless insertion into corporate decks or external AI-PPT pipelines.

## Core Pipeline

```text
Ingest & Triage (.pptx / .ppt / .pdf / images, watermark-immune)
  -> Evidence Extraction & Health Audit (typos, duplicates, highlights, Visio/screenshots)
  -> Selective Interactive Confirmation (choice dialogs where supported; never silently alter intent)
  -> Schema-Validated Diagram IR + Geometry & Readability Linting
  -> Deterministic Output: Standalone SVG + Native Editable 16:9 PPTX (multi-theme & Safe-Area ready)
```

## Key Capabilities

- **Two Core Workflows**:
  1. **Legacy Diagram Reconstruction (`skills/diagram-reconstruct/`)**: Understand messy PPT/PDF/screenshot diagrams, confirm errors and intent with the user, and rebuild clean editable diagrams.
  2. **Text / Whitepaper to Diagram (`skills/diagram-generate/`)**: Plan and compile single or multi-diagram sets (`1 overview + N deep-dives`) directly from text specs or long design docs.
- **Unified Visual Primitives**: Composes every diagram from consistent building blocks (cards, cylinders, pills, callout cards, legend boxes, step badges, layers/swimlanes with left vertical bands, real UI `image_card` frames, routed connectors, icons, and annotations).
- **Multi-Theme & Brand Palette Derivation**: 4 built-in enterprise themes (`enterprise_blue`, `consult_minimal`, `industrial_teal`, `dark_exec`) plus WCAG contrast-checked palette derivation from a brand Logo, reference PPTX header, or hex color.
- **External Template & Safe-Area Adapter**: Optional `--template` and `--safe-area` support (including edge-anchored 4:3 -> 16:9 chrome adaptation) so external AI-PPT tools or corporate decks can embed native editable diagrams cleanly.
- **Standard External Interfaces**: Uniform Python API (`diagram_agent.api`), machine-readable CLI (`diagram-agent ... --json`), and stdio MCP server (`diagram-agent-mcp`) exposing 5 tools and 3 read-only resources.

## Real-World Showcase

All 11 examples below are validated against `schemas/diagram-ir.schema.json` and compiled deterministically by `renderers/svg_renderer.py`:

| Example | Source Challenge | Diagram IR | Preview |
| --- | --- | --- | --- |
| **Platform Product Architecture** | Multi-layer matrix, bracketed portal groups, overlapping labels | [easyops-platform-architecture.ir.json](examples/easyops-platform-architecture.ir.json) | ![Platform Architecture](docs/assets/easyops-platform-architecture.svg) |
| **CMDB Functional Architecture** | In-group visual emphasis (`应用管理`), duplicated & misspelled labels | [cmdb-functional-architecture.ir.json](examples/cmdb-functional-architecture.ir.json) | ![CMDB Functional](docs/assets/cmdb-functional-architecture.svg) |
| **CMDB Model Design** | Pure static screenshot (38% slide area), spaghetti cross-lines | [cmdb-model-design.ir.json](examples/cmdb-model-design.ir.json) | ![CMDB Model](docs/assets/cmdb-model-design.svg) |
| **Hyperconverged Monitoring** | 4-tier layered matrix, color normalization, CJK wrap fix | [hyperconverged-monitoring-architecture.ir.json](examples/hyperconverged-monitoring-architecture.ir.json) | ![Hyperconverged Monitoring](docs/assets/hyperconverged-monitoring-architecture.svg) |
| **Agent Deployment Topology** | Split from a crowded 2-in-1 slide into an independent network topology | [agent-deployment-topology.ir.json](examples/agent-deployment-topology.ir.json) | ![Agent Topology](docs/assets/agent-deployment-topology.svg) |
| **Automation Engine Architecture** | Split 4-layer engine with decision diamonds, parallel flows, and group buses | [automation-engine-architecture.ir.json](examples/automation-engine-architecture.ir.json) | ![Automation Engine](docs/assets/automation-engine-architecture.svg) |
| **DevOps CI/CD Flow** | Duplicate nodes, orphan icon, mixed flow and UI screenshots | [devops-cicd-flow.ir.json](examples/devops-cicd-flow.ir.json) | ![DevOps CI/CD](docs/assets/devops-cicd-flow.svg) |
| **diagram-agent Product Architecture** | Text-to-diagram pilot: dual core highlight, shipped vs. planned shells | [diagram-agent-architecture.ir.json](examples/diagram-agent-architecture.ir.json) | ![diagram-agent Architecture](docs/assets/diagram-agent-architecture.svg) |
| **Elevo Functional Architecture (1/3)** | Long whitepaper -> multi-diagram set: customer-facing overview | [elevo-functional-architecture.ir.json](examples/elevo-functional-architecture.ir.json) | ![Elevo Overview](docs/assets/elevo-functional-architecture.svg) |
| **Elevo AI Coding Engineering Loop (2/3)** | Team pain points, 5-step SDD loop, independent QA & Harness | [elevo-ai-coding-loop.ir.json](examples/elevo-ai-coding-loop.ir.json) | ![Elevo AI Coding Loop](docs/assets/elevo-ai-coding-loop.svg) |
| **Elevo Deployment & Ecosystem (3/3)** | Containerized runtime, ports, plugins, MCP & offline mirror | [elevo-deployment-ecosystem.ir.json](examples/elevo-deployment-ecosystem.ir.json) | ![Elevo Deployment](docs/assets/elevo-deployment-ecosystem.svg) |

## Quick Start

### 1. Install

```bash
python3 -m venv .venv
.venv/bin/pip install -e .
```

### 2. Run via Unified CLI (`diagram-agent`)

Every command supports `--json` for machine-readable output:

```bash
# Ingest a legacy PPTX / .ppt / .pdf / screenshot & triage diagram slides (watermarks filtered)
.venv/bin/diagram-agent ingest path/to/deck.pptx -o tmp/evidence.json

# Derive a contrast-checked enterprise theme from a brand Logo or hex color
.venv/bin/diagram-agent theme --logo path/to/logo.png -o tmp/brand.theme.json

# Validate Diagram IR schema + run geometry & readability lint
.venv/bin/diagram-agent lint examples/cmdb-functional-architecture.ir.json

# Compile Diagram IR(s) into crisp SVG and/or native editable 16:9 PPTX
.venv/bin/diagram-agent render examples/cmdb-functional-architecture.ir.json \
  --svg dist/cmdb.svg \
  --pptx dist/cmdb.pptx \
  --theme enterprise_blue

# Export PNG previews for visual QA
.venv/bin/diagram-agent preview dist/cmdb.pptx -o tmp/preview
```

### 3. Register as an MCP Server

Add to Claude Code, Cursor, Codex, or Gemini CLI (see [docs/integration-guide.md](docs/integration-guide.md) for zero-install launch and full tool schemas):

```json
{
  "mcpServers": {
    "diagram-agent": {
      "command": "/path/to/diagram-agent/.venv/bin/diagram-agent-mcp",
      "args": []
    }
  }
}
```

### 4. Run Verification Suites

```bash
.venv/bin/python tools/validate-fixtures.py
.venv/bin/python tools/test_v05_contract.py
```

## Project Structure

```text
.
├── README.md / README_ZH.md
├── CHANGELOG.md                 # Version history (V0.1 -> V0.5)
├── pyproject.toml               # Package config exposing `diagram-agent` & `diagram-agent-mcp`
├── diagram_agent/
│   ├── api.py                   # Uniform JSON-serializable Python API (5 core capabilities)
│   ├── cli.py                   # Unified CLI (`diagram-agent`)
│   └── mcp_server.py            # Zero-extra-dependency MCP JSON-RPC 2.0 stdio server
├── renderers/
│   ├── themes.py                # 4 enterprise themes + WCAG-checked brand palette derivation
│   ├── template_shell.py        # Optional reference-shell & Safe-Area adapter
│   ├── svg_renderer.py          # Deterministic multi-theme SVG renderer
│   └── pptx_renderer.py         # Deterministic native editable 16:9 PPTX renderer
├── tools/
│   ├── ingest_source.py         # Multi-format ingress (.pptx / .ppt / .pdf / images)
│   ├── extract_ppt_evidence.py  # Native PPTX/Visio evidence extractor, watermark filter & triage
│   ├── theme_from_brand.py      # Brand color extraction CLI
│   ├── lint_diagram.py          # Geometry & readability linter CLI
│   ├── validate-fixtures.py     # Schema validation harness
│   └── test_v05_contract.py     # End-to-end CLI & MCP contract tests
├── schemas/                     # JSON Schema contracts (evidence -> IR -> validation)
├── skills/
│   ├── diagram-reconstruct/     # Workflow skill: legacy PPT/PDF/screenshot -> clean diagram
│   └── diagram-generate/        # Workflow skill: text/whitepaper -> single or multi-diagram set
├── examples/                    # Validated real-world Diagram IR examples
└── docs/
    ├── architecture.md          # Current 4-layer system architecture
    ├── agent-loop.md            # Evidence-grounded confirmation & QA loop
    ├── product-decisions.md     # Confirmed boundaries, UX & visual standards
    ├── integration-guide.md     # CLI & MCP integration guide
    ├── concepts.md              # Core conceptual vocabulary
    ├── confidence-gate.md       # Clarification & blocking rules
    ├── evidence-grounding.md    # Provenance & evidence rules
    └── benchmark.md             # Evaluation criteria
```

See [CHANGELOG.md](CHANGELOG.md) for full release history.
