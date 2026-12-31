#!/usr/bin/env python3
"""Standalone low-false-positive geometry & readability linter for Diagram IR files."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from renderers.svg_renderer import check_readability, lint_geometry


def lint_file(ir_path: Path, width: int | None = None, height: int | None = None) -> list[str]:
    ir = json.loads(ir_path.read_text(encoding="utf-8"))
    if "elements" not in ir and isinstance(ir.get("diagram_ir"), dict):
        ir = ir["diagram_ir"]
    eff_width = width
    if eff_width is None:
        max_right = max(
            (e["layout"]["x"] + e["layout"].get("width", 0) for e in ir.get("elements", []) if "layout" in e),
            default=1600,
        )
        eff_width = max(1600, int(max_right + 32))
    warnings = check_readability(ir, eff_width)
    warnings.extend(lint_geometry(ir, width=eff_width, height=height))
    return warnings


def main() -> int:
    parser = argparse.ArgumentParser(description="Run non-blocking geometry & readability lint on Diagram IR JSON.")
    parser.add_argument("paths", nargs="+", type=Path, help="IR JSON file(s) or directory containing *.ir.json.")
    parser.add_argument("--width", type=int, default=None, help="Optional fixed canvas width to check bounds against.")
    parser.add_argument("--height", type=int, default=None, help="Optional canvas height.")
    parser.add_argument("--strict", action="store_true", help="Exit with code 1 if any warnings are found.")
    args = parser.parse_args()

    files: list[Path] = []
    for p in args.paths:
        if p.is_dir():
            files.extend(sorted(p.glob("*.ir.json")))
        else:
            files.append(p)

    total_warnings = 0
    for f in files:
        warnings = lint_file(f, width=args.width, height=args.height)
        if warnings:
            total_warnings += len(warnings)
            print(f"[WARN] {f.name} ({len(warnings)} 项提示):")
            for w in warnings:
                print(f"  - {w}")
        else:
            print(f"[OK]   {f.name}")

    print(f"\n共检查 {len(files)} 个文件，发现 {total_warnings} 项非阻断提示。")
    return 1 if (args.strict and total_warnings > 0) else 0


if __name__ == "__main__":
    raise SystemExit(main())
