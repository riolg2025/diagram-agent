#!/usr/bin/env python3
"""Full-deck in-place upgrade & assembly engine (V0.4 M3).

Takes a legacy finished PPTX (4:3 or 16:9), preserves non-diagram slides intact
(with aspect-ratio-safe 4:3 -> 16:9 adaptation), replaces upgraded diagram slides
in place inside their own live-template chrome (inserting continuation slides when
a dense slide is split into 2+ diagrams), and emits both the upgraded native-editable
.pptx and an AI-friendly structured deck blueprint (.deck.json).
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from pptx import Presentation
from pptx.util import Inches

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from renderers.pptx_renderer import SLIDE_H_IN, SLIDE_W_IN, render_ir_to_slide
from renderers.template_shell import (
    _adapt_shape_geometry,
    _copy_shape_to_slide,
    _update_header_title,
    compute_safe_area_in,
    is_chrome_shape,
    is_watermark_shape,
)
from renderers.themes import resolve_theme


def _clone_full_slide_preserved(
    src_slide: Any,
    dst_prs: Presentation,
    old_w: float,
    old_h: float,
    strip_watermarks: bool = True,
) -> Any:
    """Clone a non-diagram slide intact, adapting 4:3 -> 16:9 without distorting aspect ratios."""
    dst_slide = dst_prs.slides.add_slide(dst_prs.slide_layouts[6])
    new_w = float(dst_prs.slide_width)
    new_h = float(dst_prs.slide_height)

    try:
        if src_slide.background.fill.type == 1 and src_slide.background.fill.fore_color.rgb:
            dst_slide.background.fill.solid()
            dst_slide.background.fill.fore_color.rgb = src_slide.background.fill.fore_color.rgb
    except Exception:
        pass

    for shp in src_slide.shapes:
        if strip_watermarks and is_watermark_shape(shp, old_w, old_h):
            continue
        copied = _copy_shape_to_slide(src_slide, dst_slide, shp)
        _adapt_shape_geometry(copied, old_w, old_h, new_w, new_h)
        if getattr(copied, "has_text_frame", False) and copied.text_frame.text.strip():
            copied.text_frame.word_wrap = True

    return dst_slide


def _clone_chrome_only_slide(
    src_slide: Any,
    dst_prs: Presentation,
    old_w: float,
    old_h: float,
    new_title: str | None = None,
) -> tuple[Any, tuple[float, float, float, float]]:
    """Clone only the chrome/shell of src_slide onto dst_prs and compute its interior Safe Area."""
    dst_slide = dst_prs.slides.add_slide(dst_prs.slide_layouts[6])
    new_w = float(dst_prs.slide_width)
    new_h = float(dst_prs.slide_height)

    try:
        if src_slide.background.fill.type == 1 and src_slide.background.fill.fore_color.rgb:
            dst_slide.background.fill.solid()
            dst_slide.background.fill.fore_color.rgb = src_slide.background.fill.fore_color.rgb
    except Exception:
        pass

    for shp in src_slide.shapes:
        if not is_chrome_shape(shp, old_w, old_h):
            continue
        copied = _copy_shape_to_slide(src_slide, dst_slide, shp)
        _adapt_shape_geometry(copied, old_w, old_h, new_w, new_h)

    if new_title:
        _update_header_title(dst_slide, new_h, new_title)

    safe_area = compute_safe_area_in(
        src_slide,
        old_w,
        old_h,
        target_w_in=new_w / 914400.0,
        target_h_in=new_h / 914400.0,
    )
    return dst_slide, safe_area


def parse_replace_specs(specs: list[str]) -> dict[int, list[Path]]:
    """Parse --replace '2=a.ir.json' or '3=b1.ir.json,b2.ir.json' into {slide_num: [Path, ...]}."""
    mapping: dict[int, list[Path]] = {}
    for spec in specs:
        if "=" not in spec:
            raise ValueError(f"Invalid --replace format '{spec}'. Expected '<slide_num>=<ir1.json>[,<ir2.json>]'.")
        s_num_str, paths_str = spec.split("=", 1)
        s_num = int(s_num_str.strip())
        paths = [Path(p.strip()) for p in paths_str.split(",") if p.strip()]
        mapping.setdefault(s_num, []).extend(paths)
    return mapping


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Upgrade a legacy PPTX in place: keep non-diagram slides, replace diagram slides with native editable IR."
    )
    parser.add_argument("source_pptx", type=Path, help="Path to the original legacy .pptx deck.")
    parser.add_argument(
        "--replace",
        action="append",
        default=[],
        help="Slide replacement mapping, e.g. --replace 2=examples/cmdb.ir.json (comma-separate multiple IRs to split 1 slide into N).",
    )
    parser.add_argument("--theme", type=str, default="enterprise_blue", help="Theme preset name.")
    parser.add_argument("--theme-file", type=Path, default=None, help="Custom theme JSON file.")
    parser.add_argument("--brand-color", type=str, default=None, help="Brand primary hex color.")
    parser.add_argument("--brand-logo", type=Path, default=None, help="Brand Logo image for safe palette derivation.")
    parser.add_argument("--update-title", action="store_true", help="Update header title on upgraded diagram slides to each IR's title.")
    parser.add_argument("-o", "--output", type=Path, required=True, help="Output upgraded .pptx file path.")
    args = parser.parse_args()

    replacements = parse_replace_specs(args.replace)
    theme_dict = resolve_theme(
        theme_name=args.theme,
        theme_file=args.theme_file,
        brand_color=args.brand_color,
        brand_logo=args.brand_logo,
    )

    src_prs = Presentation(str(args.source_pptx))
    old_w = float(src_prs.slide_width)
    old_h = float(src_prs.slide_height)

    dst_prs = Presentation()
    dst_prs.slide_width = Inches(SLIDE_W_IN)
    dst_prs.slide_height = Inches(SLIDE_H_IN)

    blueprint_slides: list[dict[str, Any]] = []
    out_slide_num = 0

    for src_idx, src_slide in enumerate(src_prs.slides, 1):
        if src_idx not in replacements:
            out_slide_num += 1
            _clone_full_slide_preserved(src_slide, dst_prs, old_w, old_h, strip_watermarks=True)
            blueprint_slides.append({
                "output_slide": out_slide_num,
                "source_slide": src_idx,
                "role": "preserved_non_diagram",
                "diagram_ir": None,
            })
        else:
            for ir_path in replacements[src_idx]:
                out_slide_num += 1
                ir = json.loads(ir_path.read_text(encoding="utf-8"))
                if "elements" not in ir and isinstance(ir.get("diagram_ir"), dict):
                    ir = ir["diagram_ir"]
                new_title = ir.get("title") if args.update_title else None
                dst_slide, safe_area = _clone_chrome_only_slide(
                    src_slide, dst_prs, old_w, old_h, new_title=new_title
                )
                render_ir_to_slide(
                    dst_prs,
                    ir,
                    theme_dict=theme_dict,
                    base_dir=ir_path.parent,
                    target_slide=dst_slide,
                    safe_area=safe_area,
                )
                blueprint_slides.append({
                    "output_slide": out_slide_num,
                    "source_slide": src_idx,
                    "role": "upgraded_diagram",
                    "title": ir.get("title", ""),
                    "diagram_ir": str(ir_path),
                    "safe_area_in": list(safe_area),
                })

    args.output.parent.mkdir(parents=True, exist_ok=True)
    dst_prs.save(str(args.output))

    blueprint_path = args.output.with_suffix(".deck.json")
    blueprint = {
        "source_deck": str(args.source_pptx),
        "output_deck": str(args.output),
        "theme": theme_dict.get("name", args.theme),
        "source_slide_count": len(src_prs.slides),
        "output_slide_count": out_slide_num,
        "slides": blueprint_slides,
    }
    blueprint_path.write_text(json.dumps(blueprint, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print(f"Upgraded {len(src_prs.slides)} -> {out_slide_num} slide(s): {args.output}")
    print(f"Saved AI-friendly deck blueprint: {blueprint_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
