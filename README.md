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

1. **Legacy Diagram Reconstruction & Standardization (MVP — Active)**:
   Take inconsistent or hand-drawn PPT architecture, flow, topology, or swimlane diagrams (including static screenshots), understand them faithfully, confirm fixes with the user, and output clean standalone diagrams ready to drop back into slides or docs.
2. **Text / Document to Diagram (Next)**:
   Generate standardized architecture and process diagrams directly from text descriptions or design docs using the same Diagram IR and deterministic renderer.

## Confirmed Product Principles

- **Diagram-only scope**: Focus on reconstructing the diagram itself as a clean standalone asset; surrounding slide bullets and titles are treated as context evidence, not full-slide beautification.
- **No duplicate titles inside diagrams**: Slide titles stay in IR metadata for context and are not rendered inside the diagram by default (`--show-title` is opt-in), avoiding double titles when pasted back into presentations.
- **Unified visual building blocks**: Instead of rigid textbook diagram categories, all diagrams compose from unified primitives (cards, layers/containers, dashed zones, connectors, emphasis, icons, and annotations).
- **AI-editable first**: Prioritize a clean, schema-validated Diagram IR + deterministic SVG rendering so future edits can be performed reliably by AI without manual drag-and-drop.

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
.venv/bin/pip install jsonschema python-pptx
```

### 2. Validate All Schemas & Fixtures

```bash
.venv/bin/python tools/validate-fixtures.py
```

### 3. Extract PPTX Evidence & Run Diagram Health Check

```bash
.venv/bin/python tools/extract_ppt_evidence.py path/to/deck.pptx -o tmp/evidence.json
```

Outputs schema-validated evidence (`schemas/evidence.schema.json`) and automatically flags typos, duplicate labels, isolated shapes, in-group highlights, and large embedded screenshots.

### 4. Render a Diagram IR to SVG

```bash
.venv/bin/python renderers/svg_renderer.py examples/cmdb-functional-architecture.ir.json -o dist/cmdb-functional-architecture.svg
```

Add `--show-title` only if you want the metadata title rendered inside the canvas.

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
│   └── assets/                  # Rendered SVG previews for showcase
├── schemas/                     # Stable JSON Schema contracts (evidence -> IR -> validation)
├── tools/
│   ├── extract_ppt_evidence.py  # PPTX evidence extractor & diagram health checker
│   └── validate-fixtures.py     # Schema validation harness
├── renderers/
│   └── svg_renderer.py          # Deterministic Enterprise Blue-Slate SVG renderer
├── examples/                    # Real-world validated Diagram IR examples
├── knowledge/
├── skills/
│   ├── diagram-reconstruct/     # Scenario 1 Skill: PPTX/screenshot -> clean diagram
│   └── diagram-generate/        # Scenario 2 Skill: text/long doc -> single or multi-diagram set
└── benchmark/
```

## Current Status

- **V0.1 Spec**: Completed — core concepts, agent loop, confidence gate, and 7 draft JSON Schemas.
- **V0.2 Working Skill & Engine (Active)**:
  - [x] PPTX evidence extractor & automated diagram health checker (`tools/extract_ppt_evidence.py`)
  - [x] Deterministic SVG renderer with unified visual building blocks (`renderers/svg_renderer.py`)
  - [x] 11 real-world enterprise diagrams validated & rendered (7 from Scenario 1 full 6-slide PPTX + 4 from Scenario 2 text/whitepaper multi-diagram sets)
  - [x] Packaged Scenario 1 workflow as a reusable Agent Skill (`skills/diagram-reconstruct/SKILL.md`)
  - [x] Packaged Scenario 2 workflow as a reusable Agent Skill (`skills/diagram-generate/SKILL.md`) with domain-expert recommendations & multi-diagram decomposition
