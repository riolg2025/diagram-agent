#!/usr/bin/env python3
"""Zero-extra-dependency Model Context Protocol (MCP) stdio server for diagram-agent (V0.5).

Implements JSON-RPC 2.0 over stdio (supporting both newline-delimited JSON and
Content-Length framing) exposing the 5 core diagram-agent tools and 3 read-only resources.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from diagram_agent import __version__
from diagram_agent.api import (
    derive_theme,
    ingest_source,
    lint_diagram,
    list_themes,
    preview_diagram,
    render_diagram,
)

TOOLS: list[dict[str, Any]] = [
    {
        "name": "diagram_ingest",
        "description": (
            "Ingest a legacy .pptx, old .ppt, .pdf, or architecture screenshot(s); "
            "automatically filter diagonal/confidential watermarks, extract native text/shapes/Visio evidence, "
            "surface typos & highlights, and triage diagram slides vs. non-diagram slides."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "inputs": {
                    "type": "array",
                    "items": {"type": "string"},
                    "minItems": 1,
                    "description": "Absolute or repo-relative file path(s): .pptx, .ppt, .pdf, or image(s).",
                },
                "slide": {
                    "type": "integer",
                    "minimum": 1,
                    "description": "Optional 1-based slide/page number filter.",
                },
                "output_path": {
                    "type": "string",
                    "description": "Optional path to save the unified evidence JSON report.",
                },
            },
            "required": ["inputs"],
        },
    },
    {
        "name": "diagram_derive_theme",
        "description": (
            "Derive a WCAG contrast-checked enterprise diagram theme from a brand Logo image, "
            "reference PPTX header, primary hex color, or built-in preset "
            "(enterprise_blue, consult_minimal, industrial_teal, dark_exec)."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "preset": {
                    "type": "string",
                    "default": "enterprise_blue",
                    "description": "Built-in theme preset name.",
                },
                "logo": {"type": "string", "description": "Path to a brand Logo image."},
                "pptx": {"type": "string", "description": "Path to a reference PPTX to sample brand colors."},
                "color": {"type": "string", "description": "Primary hex color (e.g. '#0084CF' or '#0084CF,#0F766E')."},
                "output_path": {"type": "string", "description": "Optional path to save derived theme JSON."},
            },
        },
    },
    {
        "name": "diagram_lint",
        "description": (
            "Validate a Diagram IR file or inline JSON object against the official schema and run "
            "low-false-positive geometry & readability checks (bounds, node overlap, text overflow, "
            "connector crossings, and small font readability)."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "ir_path": {"type": "string", "description": "Path to a Diagram IR JSON file."},
                "diagram_ir": {"type": "object", "description": "Inline Diagram IR JSON object (alternative to ir_path)."},
                "width": {"type": "integer", "description": "Optional fixed canvas width in px."},
                "height": {"type": "integer", "description": "Optional fixed canvas height in px."},
                "validate_schema": {"type": "boolean", "default": True},
            },
        },
    },
    {
        "name": "diagram_render",
        "description": (
            "Deterministically compile one or more Diagram IR files (or an inline Diagram IR object) "
            "into crisp SVG and/or native editable 16:9 PowerPoint (.pptx) slides. Supports built-in themes, "
            "brand Logo/hex color derivation, optional reference PPTX chrome (--template), and Safe Area fitting."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "ir_paths": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Path(s) to Diagram IR JSON file(s). Each IR becomes one slide in PPTX output.",
                },
                "diagram_ir": {
                    "type": "object",
                    "description": "Inline Diagram IR JSON object (alternative to ir_paths).",
                },
                "svg_output": {"type": "string", "description": "Output SVG file path (single IR) or directory (multi-IR)."},
                "pptx_output": {"type": "string", "description": "Output native editable 16:9 .pptx file path."},
                "theme": {"type": "string", "default": "enterprise_blue"},
                "theme_file": {"type": "string", "description": "Path to a custom theme JSON file."},
                "brand_color": {"type": "string", "description": "Hex color for safe palette derivation."},
                "brand_logo": {"type": "string", "description": "Brand Logo image path for safe palette derivation."},
                "section_accent": {"type": "string", "description": "Optional per-section accent hex override."},
                "template": {"type": "string", "description": "Optional reference PPTX file to clone chrome/Safe Area."},
                "template_slide": {"type": "integer", "minimum": 1, "description": "1-based slide index in template."},
                "safe_area": {
                    "type": "array",
                    "items": {"type": "number"},
                    "minItems": 4,
                    "maxItems": 4,
                    "description": "Optional Safe Area [x, y, w, h] in inches (or 0..1 slide ratios).",
                },
                "show_title": {"type": "boolean", "default": False},
                "update_title": {"type": "boolean", "default": False},
                "width": {"type": "integer"},
                "height": {"type": "integer"},
            },
        },
    },
    {
        "name": "diagram_preview",
        "description": "Render a compiled .pptx or .svg file into PNG preview image(s) for visual QA.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "input_path": {"type": "string", "description": "Path to a .pptx or .svg file."},
                "output_dir": {"type": "string", "description": "Optional output directory for PNG previews."},
                "dpi": {"type": "integer", "default": 140},
            },
            "required": ["input_path"],
        },
    },
]

RESOURCES: list[dict[str, Any]] = [
    {
        "uri": "diagram-agent://themes",
        "name": "Built-in Enterprise Themes",
        "description": "List of built-in enterprise theme presets and color tokens.",
        "mimeType": "application/json",
    },
    {
        "uri": "diagram-agent://schema/diagram-ir",
        "name": "Diagram IR JSON Schema",
        "description": "Official JSON Schema contract for Diagram IR documents.",
        "mimeType": "application/json",
    },
    {
        "uri": "diagram-agent://docs/product-decisions",
        "name": "Product Decisions & Visual Standards",
        "description": "Confirmed diagram-only boundaries, confirmation gates, and visual building blocks.",
        "mimeType": "text/markdown",
    },
]


def _call_tool(name: str, args: dict[str, Any]) -> dict[str, Any]:
    if name == "diagram_ingest":
        return ingest_source(
            inputs=args.get("inputs", []),
            slide=args.get("slide"),
            output_path=args.get("output_path"),
        )
    if name == "diagram_derive_theme":
        return derive_theme(
            preset=args.get("preset", "enterprise_blue"),
            logo=args.get("logo"),
            pptx=args.get("pptx"),
            color=args.get("color"),
            output_path=args.get("output_path"),
        )
    if name == "diagram_lint":
        src = args.get("diagram_ir") if args.get("diagram_ir") is not None else args.get("ir_path")
        if src is None:
            return {"ok": False, "data": None, "warnings": [], "error": "Provide either 'ir_path' or 'diagram_ir'."}
        return lint_diagram(
            ir_source=src,
            width=args.get("width"),
            height=args.get("height"),
            validate_schema=bool(args.get("validate_schema", True)),
        )
    if name == "diagram_render":
        sources: list[Any] = []
        if args.get("ir_paths"):
            sources.extend(args["ir_paths"])
        if args.get("diagram_ir") is not None:
            sources.append(args["diagram_ir"])
        return render_diagram(
            ir_sources=sources,
            svg_output=args.get("svg_output"),
            pptx_output=args.get("pptx_output"),
            theme=args.get("theme", "enterprise_blue"),
            theme_file=args.get("theme_file"),
            brand_color=args.get("brand_color"),
            brand_logo=args.get("brand_logo"),
            section_accent=args.get("section_accent"),
            template=args.get("template"),
            template_slide=args.get("template_slide"),
            safe_area=args.get("safe_area"),
            show_title=bool(args.get("show_title", False)),
            update_title=bool(args.get("update_title", False)),
            width=args.get("width"),
            height=args.get("height"),
        )
    if name == "diagram_preview":
        return preview_diagram(
            input_path=args.get("input_path", ""),
            output_dir=args.get("output_dir"),
            dpi=int(args.get("dpi", 140)),
        )
    return {"ok": False, "data": None, "warnings": [], "error": f"Unknown tool: {name}"}


def _read_resource(uri: str) -> tuple[str, str]:
    if uri == "diagram-agent://themes":
        return "application/json", json.dumps(list_themes()["data"], ensure_ascii=False, indent=2)
    if uri == "diagram-agent://schema/diagram-ir":
        p = ROOT / "schemas" / "diagram-ir.schema.json"
        return "application/json", p.read_text(encoding="utf-8")
    if uri == "diagram-agent://docs/product-decisions":
        p = ROOT / "docs" / "product-decisions.md"
        return "text/markdown", p.read_text(encoding="utf-8")
    raise KeyError(f"Unknown resource URI: {uri}")


def handle_request(req: dict[str, Any]) -> dict[str, Any] | None:
    req_id = req.get("id")
    method = req.get("method", "")
    params = req.get("params") or {}

    # Notifications (no id) require no response
    if req_id is None and method.startswith("notifications/"):
        return None

    def ok(result: dict[str, Any]) -> dict[str, Any]:
        return {"jsonrpc": "2.0", "id": req_id, "result": result}

    def err(code: int, message: str) -> dict[str, Any]:
        return {"jsonrpc": "2.0", "id": req_id, "error": {"code": code, "message": message}}

    if method == "initialize":
        proto = params.get("protocolVersion") or "2024-11-05"
        return ok({
            "protocolVersion": proto,
            "capabilities": {
                "tools": {},
                "resources": {},
            },
            "serverInfo": {
                "name": "diagram-agent",
                "version": __version__,
            },
        })

    if method == "ping":
        return ok({})

    if method == "tools/list":
        return ok({"tools": TOOLS})

    if method == "tools/call":
        tname = params.get("name", "")
        targs = params.get("arguments") or {}
        res = _call_tool(tname, targs)
        return ok({
            "content": [
                {
                    "type": "text",
                    "text": json.dumps(res, ensure_ascii=False, indent=2),
                }
            ],
            "isError": not res.get("ok", False),
        })

    if method == "resources/list":
        return ok({"resources": RESOURCES})

    if method == "resources/read":
        uri = params.get("uri", "")
        try:
            mime, text = _read_resource(uri)
            return ok({"contents": [{"uri": uri, "mimeType": mime, "text": text}]})
        except Exception as exc:
            return err(-32602, str(exc))

    return err(-32601, f"Method not found: {method}")


def _read_message() -> tuple[dict[str, Any] | None, str]:
    """Read one JSON-RPC message from stdin, supporting newline-delimited JSON or Content-Length framing."""
    stream = sys.stdin.buffer
    while True:
        line = stream.readline()
        if not line:
            return None, "jsonl"
        stripped = line.strip()
        if not stripped:
            continue
        if stripped.lower().startswith(b"content-length:"):
            length = int(stripped.split(b":", 1)[1].strip())
            # Consume remaining headers until empty line
            while True:
                hdr = stream.readline()
                if not hdr or hdr.strip() == b"":
                    break
            body = stream.read(length)
            return json.loads(body.decode("utf-8")), "lsp"
        return json.loads(stripped.decode("utf-8")), "jsonl"


def _write_message(payload: dict[str, Any], framing: str) -> None:
    raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    out = sys.stdout.buffer
    if framing == "lsp":
        header = f"Content-Length: {len(raw)}\r\n\r\n".encode("ascii")
        out.write(header + raw)
    else:
        out.write(raw + b"\n")
    out.flush()


def main() -> int:
    while True:
        try:
            msg, framing = _read_message()
        except Exception as exc:
            _write_message(
                {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": f"Parse error: {exc}"}},
                "jsonl",
            )
            continue
        if msg is None:
            break
        resp = handle_request(msg)
        if resp is not None:
            _write_message(resp, framing)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
