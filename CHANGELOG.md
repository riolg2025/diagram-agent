# Changelog

All notable milestones of `diagram-agent` are documented here.

## V0.5 — Standard External Integration Interface
- Added installable package configuration (`pyproject.toml`) exposing `diagram-agent` and `diagram-agent-mcp`.
- Built uniform JSON-serializable Python API (`diagram_agent/api.py`) and Unified CLI (`diagram_agent/cli.py`) covering `ingest`, `theme`, `themes`, `lint`, `render`, and `preview` with `--json` output.
- Implemented a zero-extra-dependency MCP JSON-RPC 2.0 stdio server (`diagram_agent/mcp_server.py`) exposing 5 tools (`diagram_ingest`, `diagram_derive_theme`, `diagram_lint`, `diagram_render`, `diagram_preview`) and 3 read-only resources.
- Added integration guide (`docs/integration-guide.md`) and end-to-end CLI/MCP contract test suite (`tools/test_v05_contract.py`).

## V0.4 — Multi-Theme Engine, Multi-Format Ingress & Safe-Area Adapter
- Added 4 built-in enterprise themes (`enterprise_blue`, `consult_minimal`, `industrial_teal`, `dark_exec`) and WCAG contrast-checked brand palette derivation from Logo images, reference PPTX headers, or hex colors (`renderers/themes.py`, `tools/theme_from_brand.py`).
- Added optional reference-shell & Safe-Area adapter (`renderers/template_shell.py`) with edge-anchored 4:3 -> 16:9 chrome adaptation and `--template` / `--safe-area` / `--update-title` / `--section-accent` flags.
- Added unified multi-format ingress (`tools/ingest_source.py` supporting `.pptx`, legacy `.ppt` via LibreOffice, `.pdf`, and standalone images), automated watermark filtering, and diagram-slide triage (`tools/extract_ppt_evidence.py`).
- Added interactive choice-dialog confirmation and watermark-immunity rules to `skills/diagram-reconstruct/SKILL.md` and `skills/diagram-generate/SKILL.md`.
- Explicitly retired full-deck non-diagram slide conversion after real-world deck testing to keep the project strictly focused on diagram quality.

## V0.3 — Rich Primitives, Geometry Linter & Native Editable PPTX
- Expanded visual building blocks (database cylinders, pills, callout cards, legend boxes, step badges, left vertical phase bands, real UI `image_card` frames, and styled connector pills).
- Upgraded `tools/extract_ppt_evidence.py` with Visio OLE, WMF/EMF, and faint/dashed connector extraction.
- Added low-false-positive, non-blocking geometry & readability linter (`tools/lint_diagram.py`).
- Added deterministic native editable 16:9 PowerPoint exporter (`renderers/pptx_renderer.py`).

## V0.2 — Working Engine, Showcase & Reusable Skills
- Built deterministic Enterprise Blue-Slate SVG renderer (`renderers/svg_renderer.py`) and PPTX evidence extractor (`tools/extract_ppt_evidence.py`).
- Validated 11 real-world enterprise showcase diagrams across both legacy reconstruction and text/whitepaper generation.
- Authored reusable Agent Skills: `skills/diagram-reconstruct/` and `skills/diagram-generate/`.

## V0.1 — Spec & Schema Foundation
- Defined core conceptual vocabulary, evidence-grounded agent loop, confidence gate, and 7 draft JSON Schemas under `schemas/`.
