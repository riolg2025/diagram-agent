# External Integration Guide (Unified CLI & MCP Server)

`diagram-agent` exposes its diagram understanding, theming, linting, and deterministic SVG/PPTX rendering kernel through two standard interfaces:

1. **Unified CLI (`diagram-agent`)** — ideal for shell scripts, CI pipelines, and external AI-PPT backends (`--json` returns a stable machine-readable envelope).
2. **Local MCP Server (`diagram-agent-mcp`)** — zero-extra-dependency JSON-RPC 2.0 stdio server for Claude Code, Cursor, Codex, Gemini CLI, Windsurf, and WorkBuddy.

## 1. One-Time Local Install

```bash
python3 -m venv .venv
.venv/bin/pip install -e .
```

After installation, both commands are available inside `.venv/bin/`:
- `.venv/bin/diagram-agent`
- `.venv/bin/diagram-agent-mcp`

## 2. Unified CLI Quick Reference

Every subcommand supports `--json` and returns the same envelope:

```json
{
  "ok": true,
  "data": { "...": "..." },
  "warnings": [],
  "error": null
}
```

### Common Commands

```bash
# 1. Ingest a legacy PPTX / .ppt / .pdf / screenshot & triage diagram slides (watermarks auto-filtered)
diagram-agent ingest path/to/legacy.pptx -o tmp/evidence.json --json

# 2. Derive a WCAG-checked enterprise theme from a brand Logo or hex color
diagram-agent theme --logo path/to/logo.png -o tmp/brand.theme.json --json
diagram-agent themes --json

# 3. Validate Diagram IR schema + run low-false-positive geometry & readability lint
diagram-agent lint examples/cmdb-functional-architecture.ir.json --json

# 4. Compile Diagram IR(s) into crisp SVG and/or native editable 16:9 PPTX
diagram-agent render examples/cmdb-functional-architecture.ir.json \
  --svg dist/cmdb.svg \
  --pptx dist/cmdb.pptx \
  --theme enterprise_blue \
  --json

# 5. Render inside an external AI-PPT tool's Safe Area (x,y,w,h in inches or 0..1 ratios)
diagram-agent render examples/cmdb-functional-architecture.ir.json \
  --pptx dist/fitted.pptx \
  --brand-color "#0084CF" \
  --safe-area 0.5,1.1,12.3,5.9 \
  --json

# 6. Export PNG preview(s) for automated visual QA
diagram-agent preview dist/cmdb.pptx -o tmp/preview --json
```

## 3. Registering the MCP Server

Point any MCP-compatible host to `.venv/bin/diagram-agent-mcp` (replace `/path/to/diagram-agent` with your local clone path):

### Claude Code / Cursor / Codex / Gemini CLI (`mcpServers` JSON)

**Option A — Installed Console Script (after `.venv/bin/pip install -e .`):**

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

**Option B — Zero-Install Direct Python Launch (no `pip install -e .` needed):**

```json
{
  "mcpServers": {
    "diagram-agent": {
      "command": "/path/to/diagram-agent/.venv/bin/python",
      "args": ["-m", "diagram_agent.mcp_server"],
      "env": {
        "PYTHONPATH": "/path/to/diagram-agent"
      }
    }
  }
}
```

### Exposed MCP Tools

| Tool Name | Purpose |
| --- | --- |
| `diagram_ingest` | Read `.pptx` / `.ppt` / `.pdf` / images, filter watermarks, and triage diagram slides |
| `diagram_derive_theme` | Derive a safe enterprise palette from Logo, PPTX header, hex color, or built-in preset |
| `diagram_lint` | Validate Diagram IR (file or inline object) against schema + geometry/readability lint |
| `diagram_render` | Compile Diagram IR(s) to SVG and/or native editable 16:9 `.pptx` with optional theme & Safe Area |
| `diagram_preview` | Export `.pptx` or `.svg` to PNG preview image(s) for visual QA |

### Exposed MCP Resources

- `diagram-agent://themes` — Built-in enterprise theme presets and color tokens
- `diagram-agent://schema/diagram-ir` — Official Diagram IR JSON Schema
- `diagram-agent://docs/product-decisions` — Confirmed product boundaries and visual standards

## 4. Contract Verification

Run the automated V0.5 contract test suite anytime after modifying renderers or tools:

```bash
.venv/bin/python tools/test_v05_contract.py
```
