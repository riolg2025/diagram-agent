#!/usr/bin/env python3
"""Extract brand colors from a Logo image, PPTX deck header, or hex value and
derive a contrast-safe enterprise theme JSON for svg_renderer and pptx_renderer."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from renderers.themes import (
    contrast_ratio,
    derive_theme_from_hex,
    extract_brand_colors_from_image,
    extract_brand_colors_from_pptx,
)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Derive a safe enterprise diagram theme from a brand Logo, PPTX deck, or hex color."
    )
    src = parser.add_mutually_exclusive_group(required=True)
    src.add_argument("--logo", type=Path, help="Path to a brand Logo image (.png/.jpg/.webp).")
    src.add_argument("--pptx", type=Path, help="Path to a finished reference PPTX deck (extracts cover/header color).")
    src.add_argument("--color", type=str, help="Primary hex color (or 'primary,secondary', e.g. '#C8102E,#0F766E').")
    parser.add_argument("--name", type=str, default="brand_custom", help="Theme name stored in output JSON.")
    parser.add_argument("-o", "--output", type=Path, default=None, help="Optional output .theme.json file path.")
    args = parser.parse_args()

    if args.logo:
        primary, secondary = extract_brand_colors_from_image(args.logo)
        source_desc = f"Logo ({args.logo.name})"
    elif args.pptx:
        primary, secondary = extract_brand_colors_from_pptx(args.pptx)
        source_desc = f"PPTX header/cover ({args.pptx.name})"
    else:
        parts = [p.strip() for p in args.color.split(",") if p.strip()]
        primary = parts[0]
        secondary = parts[1] if len(parts) > 1 else None
        source_desc = f"Hex ({args.color})"

    theme = derive_theme_from_hex(primary, secondary, name=args.name)

    p_dark = theme["nodes"]["portal"]["fill"]
    p_mid = theme["accent"]
    p_soft = theme["nodes"]["standard"]["fill"]
    p_txt = theme["nodes"]["standard"]["text"]

    print(f"Source        : {source_desc}")
    print(f"Extracted     : primary={primary}" + (f", secondary={secondary}" if secondary else ""))
    print(f"Derived Dark  : {p_dark}  (white text contrast: {contrast_ratio('#FFFFFF', p_dark):.2f}:1)")
    print(f"Derived Mid   : {p_mid}  (white text contrast: {contrast_ratio('#FFFFFF', p_mid):.2f}:1)")
    print(f"Derived Soft  : {p_soft}  (dark text {p_txt} contrast: {contrast_ratio(p_txt, p_soft):.2f}:1)")

    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(theme, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"Wrote theme   : {args.output}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
