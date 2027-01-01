#!/usr/bin/env python3
"""Unified CLI for diagram-agent (V0.5).

Subcommands:
  diagram-agent ingest   <files...>  Extract evidence, filter watermarks & triage diagram slides
  diagram-agent theme    [options]   Derive a contrast-checked enterprise theme from Logo/PPTX/hex/preset
  diagram-agent themes               List all built-in enterprise theme presets
  diagram-agent lint     <irs...>    Validate Diagram IR schema & run geometry/readability lint
  diagram-agent render   <irs...>    Compile Diagram IR(s) into SVG and/or native editable 16:9 PPTX
  diagram-agent preview  <file>      Render .pptx or .svg into PNG preview image(s)
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from diagram_agent import __version__
from diagram_agent.api import (
    derive_theme,
    ingest_source,
    lint_diagram,
    list_themes,
    preview_diagram,
    render_diagram,
)


def _emit(result: dict[str, Any], as_json: bool, human_fn: Any = None) -> int:
    if as_json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        if not result["ok"]:
            print(f"[ERROR] {result['error']}", file=sys.stderr)
        elif human_fn is not None:
            human_fn(result)
        else:
            print(json.dumps(result["data"], ensure_ascii=False, indent=2))
        for w in result.get("warnings") or []:
            print(f"[WARN]  {w}", file=sys.stderr)
    return 0 if result["ok"] else 1


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="diagram-agent",
        description="Evidence-grounded diagram understanding, linting, and deterministic SVG/PPTX engine.",
    )
    parser.add_argument("--version", action="version", version=f"diagram-agent {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    # ingest
    p_ing = sub.add_parser("ingest", help="Read .pptx/.ppt/.pdf/images, filter watermarks & triage diagram slides.")
    p_ing.add_argument("inputs", nargs="+", type=Path, help="Input file(s): .pptx, .ppt, .pdf, or image(s).")
    p_ing.add_argument("--slide", type=int, default=None, help="Optional 1-based slide/page filter.")
    p_ing.add_argument("-o", "--output", type=Path, default=None, help="Save unified evidence JSON to path.")
    p_ing.add_argument("--json", action="store_true", help="Emit machine-readable JSON envelope.")

    # theme
    p_th = sub.add_parser("theme", help="Derive a safe enterprise palette from Logo, PPTX header, hex, or preset.")
    p_th.add_argument("--preset", type=str, default="enterprise_blue", help="Built-in preset name.")
    p_th.add_argument("--logo", type=Path, default=None, help="Brand Logo image.")
    p_th.add_argument("--pptx", type=Path, default=None, help="Reference PPTX file to sample brand colors from.")
    p_th.add_argument("--color", type=str, default=None, help="Primary hex color (or 'primary,secondary').")
    p_th.add_argument("-o", "--output", type=Path, default=None, help="Write derived theme JSON to path.")
    p_th.add_argument("--json", action="store_true", help="Emit machine-readable JSON envelope.")

    # themes
    p_ths = sub.add_parser("themes", help="List built-in enterprise theme presets.")
    p_ths.add_argument("--json", action="store_true", help="Emit machine-readable JSON envelope.")

    # lint
    p_lnt = sub.add_parser("lint", help="Validate Diagram IR schema & run geometry/readability linter.")
    p_lnt.add_argument("paths", nargs="+", type=Path, help="Diagram IR JSON file(s) or directory.")
    p_lnt.add_argument("--width", type=int, default=None, help="Optional fixed canvas width.")
    p_lnt.add_argument("--height", type=int, default=None, help="Optional canvas height.")
    p_lnt.add_argument("--no-schema", action="store_true", help="Skip JSON Schema validation.")
    p_lnt.add_argument("--strict", action="store_true", help="Exit with code 1 if any warnings or schema errors exist.")
    p_lnt.add_argument("--json", action="store_true", help="Emit machine-readable JSON envelope.")

    # render
    p_ren = sub.add_parser("render", help="Compile Diagram IR(s) into SVG and/or native editable 16:9 PPTX.")
    p_ren.add_argument("inputs", nargs="+", type=Path, help="Diagram IR JSON file(s).")
    p_ren.add_argument("--svg", type=Path, default=None, help="Output SVG file (single IR) or directory (multi-IR).")
    p_ren.add_argument("--pptx", type=Path, default=None, help="Output native editable 16:9 .pptx file.")
    p_ren.add_argument("--theme", type=str, default="enterprise_blue", help="Theme preset name.")
    p_ren.add_argument("--theme-file", type=Path, default=None, help="Custom theme JSON file.")
    p_ren.add_argument("--brand-color", type=str, default=None, help="Derive safe theme from hex color.")
    p_ren.add_argument("--brand-logo", type=Path, default=None, help="Derive safe theme from brand Logo image.")
    p_ren.add_argument("--section-accent", type=str, default=None, help="Optional section accent hex override.")
    p_ren.add_argument("--template", type=Path, default=None, help="Optional reference PPTX shell for Safe Area rendering.")
    p_ren.add_argument("--template-slide", type=int, default=None, help="1-based slide index in --template.")
    p_ren.add_argument("--safe-area", type=str, default=None, help="Manual Safe Area 'x,y,w,h' in inches or 0..1 ratios.")
    p_ren.add_argument("--show-title", action="store_true", help="Render metadata title inside diagram canvas.")
    p_ren.add_argument("--update-title", action="store_true", help="Update cloned template header title to IR title.")
    p_ren.add_argument("--width", type=int, default=None, help="Optional fixed IR canvas width.")
    p_ren.add_argument("--height", type=int, default=None, help="Optional fixed IR canvas height.")
    p_ren.add_argument("--json", action="store_true", help="Emit machine-readable JSON envelope.")

    # preview
    p_pre = sub.add_parser("preview", help="Render .pptx or .svg file into PNG preview image(s).")
    p_pre.add_argument("input", type=Path, help="Input .pptx or .svg file.")
    p_pre.add_argument("-o", "--output-dir", type=Path, default=None, help="Output directory for PNG previews.")
    p_pre.add_argument("--dpi", type=int, default=140, help="Rasterization DPI (default: 140).")
    p_pre.add_argument("--json", action="store_true", help="Emit machine-readable JSON envelope.")

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command == "ingest":
        res = ingest_source(args.inputs, slide=args.slide, output_path=args.output)
        def _human(r: dict[str, Any]) -> None:
            d = r["data"]
            print(f"文件：{d['source_file']}（{d['source_type']}，{d['aspect_ratio']}，共 {d['slide_count']} 页）")
            print(f"待重绘架构图页：{d['diagram_slides'] or '无'} | 非图页（跳过）：{d['non_diagram_slides'] or '无'}")
            if d.get("output_path"):
                print(f"证据清单已保存：{d['output_path']}")
        return _emit(res, args.json, _human)

    if args.command == "theme":
        res = derive_theme(preset=args.preset, logo=args.logo, pptx=args.pptx, color=args.color, output_path=args.output)
        def _human(r: dict[str, Any]) -> None:
            d = r["data"]
            cc = d["contrast_checks"]
            print(f"主题来源：{d['source']} | 名称：{d['theme'].get('name')}")
            print(f"对比度校验：深色主调 {cc['dark_on_white']}:1 | 强调色 {cc['accent_on_white']}:1")
            if d.get("output_path"):
                print(f"主题文件已保存：{d['output_path']}")
        return _emit(res, args.json, _human)

    if args.command == "themes":
        res = list_themes()
        def _human(r: dict[str, Any]) -> None:
            for it in r["data"]["themes"]:
                print(f"- {it['name']:18s} ({it['mode']})  accent={it['accent']}  bg={it['canvas_bg']}")
        return _emit(res, args.json, _human)

    if args.command == "lint":
        files: list[Path] = []
        for p in args.paths:
            if p.is_dir():
                files.extend(sorted(p.glob("*.ir.json")))
            else:
                files.append(p)
        results = []
        all_warnings: list[str] = []
        any_failed = False
        for f in files:
            r = lint_diagram(f, width=args.width, height=args.height, validate_schema=not args.no_schema)
            if not r["ok"]:
                any_failed = True
                results.append({"file": str(f), "ok": False, "error": r["error"]})
            else:
                d = r["data"]
                if not d["passed"]:
                    any_failed = True
                results.append({"file": str(f), **d, "warnings": r["warnings"]})
                all_warnings.extend(r["warnings"])
        envelope = {
            "ok": not (args.strict and any_failed),
            "data": {"file_count": len(files), "all_passed": not any_failed, "results": results},
            "warnings": all_warnings,
            "error": "Strict lint failed with schema errors or warnings." if (args.strict and any_failed) else None,
        }
        def _human(r: dict[str, Any]) -> None:
            for it in r["data"]["results"]:
                status = "OK" if it.get("passed") else "WARN"
                print(f"[{status:4s}] {Path(it['file']).name} (schema_valid={it.get('schema_valid')}, warnings={it.get('warning_count', 0)})")
        return _emit(envelope, args.json, _human)

    if args.command == "render":
        res = render_diagram(
            ir_sources=args.inputs,
            svg_output=args.svg,
            pptx_output=args.pptx,
            theme=args.theme,
            theme_file=args.theme_file,
            brand_color=args.brand_color,
            brand_logo=args.brand_logo,
            section_accent=args.section_accent,
            template=args.template,
            template_slide=args.template_slide,
            safe_area=args.safe_area,
            show_title=args.show_title,
            update_title=args.update_title,
            width=args.width,
            height=args.height,
        )
        def _human(r: dict[str, Any]) -> None:
            d = r["data"]
            print(f"渲染完成（主题：{d['theme']}，共 {d['diagram_count']} 张图）")
            if d.get("svg_files"):
                print("SVG：", ", ".join(d["svg_files"]))
            if d.get("pptx_file"):
                print("PPTX：", d["pptx_file"])
        return _emit(res, args.json, _human)

    if args.command == "preview":
        res = preview_diagram(args.input, output_dir=args.output_dir, dpi=args.dpi)
        def _human(r: dict[str, Any]) -> None:
            d = r["data"]
            print(f"已导出 {d['page_count']} 张高清预览图：")
            for p in d["png_files"]:
                print(f"  - {p}")
        return _emit(res, args.json, _human)

    return 1


if __name__ == "__main__":
    raise SystemExit(main())
