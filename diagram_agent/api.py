"""Unified programmatic API for diagram-agent (V0.5).

All public functions return a JSON-serializable envelope:
  {"ok": bool, "data": dict | None, "warnings": list[str], "error": str | None}
"""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator
from pptx import Presentation
from pptx.util import Inches

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from renderers.pptx_renderer import SLIDE_H_IN, SLIDE_W_IN, render_ir_to_slide
from renderers.svg_renderer import check_readability, lint_geometry, render_svg
from renderers.template_shell import create_slide_from_live_template
from renderers.themes import (
    THEMES,
    contrast_ratio,
    derive_theme_from_hex,
    extract_brand_colors_from_image,
    extract_brand_colors_from_pptx,
    resolve_theme,
)
from tools.ingest_source import (
    IMAGE_EXTS,
    _convert_legacy_ppt_to_pptx,
    _find_soffice,
    ingest_images,
    ingest_pdf,
    ingest_pptx,
)


def _ok(data: dict[str, Any], warnings: list[str] | None = None) -> dict[str, Any]:
    return {"ok": True, "data": data, "warnings": warnings or [], "error": None}


def _err(message: str, warnings: list[str] | None = None) -> dict[str, Any]:
    return {"ok": False, "data": None, "warnings": warnings or [], "error": message}


def _load_ir(ir_source: str | Path | dict[str, Any]) -> tuple[dict[str, Any], Path | None]:
    if isinstance(ir_source, dict):
        ir = ir_source
        base_dir = None
    else:
        p = Path(ir_source)
        ir = json.loads(p.read_text(encoding="utf-8"))
        base_dir = p.parent
    if "elements" not in ir and isinstance(ir.get("diagram_ir"), dict):
        ir = ir["diagram_ir"]
    return ir, base_dir


def _parse_safe_area(safe_area: str | list[float] | tuple[float, float, float, float] | None) -> tuple[float, float, float, float] | None:
    if safe_area is None:
        return None
    if isinstance(safe_area, str):
        vals = [float(v.strip()) for v in safe_area.split(",") if v.strip()]
    else:
        vals = [float(v) for v in safe_area]
    if len(vals) != 4:
        raise ValueError("safe_area must contain 4 numbers: x,y,w,h (inches or 0..1 ratios)")
    if all(0.0 <= v <= 1.0 for v in vals):
        return (vals[0] * SLIDE_W_IN, vals[1] * SLIDE_H_IN, vals[2] * SLIDE_W_IN, vals[3] * SLIDE_H_IN)
    return (vals[0], vals[1], vals[2], vals[3])


def list_themes() -> dict[str, Any]:
    """Return all built-in enterprise theme presets with key color tokens."""
    items = []
    for name, cfg in THEMES.items():
        items.append({
            "name": name,
            "mode": cfg.get("mode", "light"),
            "canvas_bg": cfg.get("canvas_bg"),
            "accent": cfg.get("accent"),
            "title_color": cfg.get("title_color"),
        })
    return _ok({"themes": items, "count": len(items)})


def ingest_source(
    inputs: list[str | Path],
    slide: int | None = None,
    output_path: str | Path | None = None,
) -> dict[str, Any]:
    """Ingest .pptx, legacy .ppt, .pdf, or image(s) into unified evidence + diagram triage."""
    try:
        paths = [Path(p) for p in inputs]
        if not paths:
            return _err("At least one input file path is required.")
        for p in paths:
            if not p.exists():
                return _err(f"Input file not found: {p}")

        first = paths[0]
        ext = first.suffix.lower()

        if len(paths) > 1 or ext in IMAGE_EXTS:
            img_paths = [p for p in paths if p.suffix.lower() in IMAGE_EXTS]
            if not img_paths:
                return _err("Multiple inputs must be image files (png/jpg/webp/bmp/tiff).")
            report = ingest_images(img_paths)
        elif ext == ".pptx":
            report = ingest_pptx(first, slide_filter=slide)
        elif ext == ".ppt":
            with tempfile.TemporaryDirectory() as td:
                converted = _convert_legacy_ppt_to_pptx(first, Path(td))
                report = ingest_pptx(converted, slide_filter=slide)
                report["source_file"] = first.name
                report["source_type"] = "legacy_ppt"
        elif ext == ".pdf":
            report = ingest_pdf(first, slide_filter=slide)
        else:
            return _err(f"Unsupported input format '{ext}'. Supported: .pptx, .ppt, .pdf, png/jpg/webp.")

        saved_to = None
        if output_path is not None:
            out_p = Path(output_path)
            out_p.parent.mkdir(parents=True, exist_ok=True)
            out_p.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            saved_to = str(out_p)

        diagram_slides = [
            s["slide_number"]
            for s in report.get("slides", [])
            if s.get("triage") == "diagram_reconstruct"
        ]
        non_diagram_slides = [
            s["slide_number"]
            for s in report.get("slides", [])
            if s.get("triage") != "diagram_reconstruct"
        ]
        return _ok({
            "source_file": report.get("source_file"),
            "source_type": report.get("source_type"),
            "aspect_ratio": report.get("aspect_ratio"),
            "slide_count": report.get("slide_count"),
            "diagram_slides": diagram_slides,
            "non_diagram_slides": non_diagram_slides,
            "output_path": saved_to,
            "report": report,
        })
    except Exception as exc:
        return _err(str(exc))


def derive_theme(
    preset: str = "enterprise_blue",
    logo: str | Path | None = None,
    pptx: str | Path | None = None,
    color: str | None = None,
    output_path: str | Path | None = None,
) -> dict[str, Any]:
    """Derive a WCAG contrast-checked enterprise theme from a Logo, PPTX header, hex color, or preset."""
    try:
        source_label = f"preset:{preset}"
        extracted: dict[str, Any] = {}

        if logo is not None:
            logo_p = Path(logo)
            if not logo_p.exists():
                return _err(f"Logo image not found: {logo_p}")
            primary, secondary = extract_brand_colors_from_image(logo_p)
            theme_dict = derive_theme_from_hex(primary, secondary)
            source_label = f"logo:{logo_p.name}"
            extracted = {"primary": primary, "secondary": secondary}
        elif pptx is not None:
            pptx_p = Path(pptx)
            if not pptx_p.exists():
                return _err(f"PPTX file not found: {pptx_p}")
            primary, secondary = extract_brand_colors_from_pptx(pptx_p)
            theme_dict = derive_theme_from_hex(primary, secondary)
            source_label = f"pptx:{pptx_p.name}"
            extracted = {"primary": primary, "secondary": secondary}
        elif color is not None:
            parts = [c.strip() for c in color.split(",") if c.strip()]
            primary = parts[0]
            secondary = parts[1] if len(parts) > 1 else None
            theme_dict = derive_theme_from_hex(primary, secondary)
            source_label = f"hex:{color}"
            extracted = {"primary": primary, "secondary": secondary}
        else:
            if preset not in THEMES:
                return _err(f"Unknown theme preset '{preset}'. Available: {', '.join(THEMES.keys())}")
            theme_dict = resolve_theme(theme_name=preset)

        saved_to = None
        if output_path is not None:
            out_p = Path(output_path)
            out_p.parent.mkdir(parents=True, exist_ok=True)
            out_p.write_text(json.dumps(theme_dict, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            saved_to = str(out_p)

        dark_hex = theme_dict.get("core_grad_start", "#1D4ED8")
        mid_hex = theme_dict.get("accent", "#2563EB")
        return _ok({
            "source": source_label,
            "extracted": extracted,
            "contrast_checks": {
                "dark_on_white": round(contrast_ratio(dark_hex, "#FFFFFF"), 2),
                "accent_on_white": round(contrast_ratio(mid_hex, "#FFFFFF"), 2),
            },
            "output_path": saved_to,
            "theme": theme_dict,
        })
    except Exception as exc:
        return _err(str(exc))


def lint_diagram(
    ir_source: str | Path | dict[str, Any],
    width: int | None = None,
    height: int | None = None,
    validate_schema: bool = True,
) -> dict[str, Any]:
    """Validate Diagram IR schema and run low-false-positive geometry & readability checks."""
    try:
        ir, _ = _load_ir(ir_source)
        schema_errors: list[str] = []

        if validate_schema:
            schema_path = ROOT / "schemas" / "diagram-ir.schema.json"
            if schema_path.exists():
                schema = json.loads(schema_path.read_text(encoding="utf-8"))
                validator = Draft202012Validator(schema)
                for err in sorted(validator.iter_errors(ir), key=lambda e: list(e.path)):
                    loc = ".".join(str(p) for p in err.path) or "(root)"
                    schema_errors.append(f"{loc}: {err.message}")

        eff_width = width
        if eff_width is None:
            max_right = max(
                (e["layout"]["x"] + e["layout"].get("width", 0) for e in ir.get("elements", []) if "layout" in e),
                default=1600,
            )
            eff_width = max(1600, int(max_right + 32))

        warnings = check_readability(ir, eff_width) + lint_geometry(ir, width=eff_width, height=height)
        return _ok(
            {
                "id": ir.get("id", ""),
                "title": ir.get("title", ""),
                "element_count": len(ir.get("elements", [])),
                "canvas_width_checked": eff_width,
                "schema_valid": len(schema_errors) == 0,
                "schema_errors": schema_errors,
                "warning_count": len(warnings),
                "passed": len(schema_errors) == 0 and len(warnings) == 0,
            },
            warnings=warnings,
        )
    except Exception as exc:
        return _err(str(exc))


def render_diagram(
    ir_sources: list[str | Path | dict[str, Any]],
    svg_output: str | Path | None = None,
    pptx_output: str | Path | None = None,
    theme: str = "enterprise_blue",
    theme_file: str | Path | None = None,
    brand_color: str | None = None,
    brand_logo: str | Path | None = None,
    section_accent: str | None = None,
    template: str | Path | None = None,
    template_slide: int | None = None,
    safe_area: str | list[float] | tuple[float, float, float, float] | None = None,
    show_title: bool = False,
    update_title: bool = False,
    width: int | None = None,
    height: int | None = None,
) -> dict[str, Any]:
    """Compile one or more Diagram IRs into SVG and/or native editable 16:9 PowerPoint (.pptx)."""
    try:
        if not ir_sources:
            return _err("At least one Diagram IR file or object is required.")
        if svg_output is None and pptx_output is None:
            return _err("Specify at least one output: svg_output and/or pptx_output.")

        theme_dict = resolve_theme(
            theme_name=theme,
            theme_file=Path(theme_file) if theme_file else None,
            brand_color=section_accent or brand_color,
            brand_logo=Path(brand_logo) if (brand_logo and not section_accent) else None,
        )
        manual_box = _parse_safe_area(safe_area)

        loaded = [_load_ir(src) for src in ir_sources]
        all_warnings: list[str] = []
        outputs: dict[str, Any] = {}

        # 1. SVG output (supports single IR -> exact file, or multiple IRs -> directory or stem-indexed files)
        if svg_output is not None:
            svg_out_p = Path(svg_output)
            svg_files: list[str] = []
            for idx, (ir, _) in enumerate(loaded, 1):
                w_eff = width if width is not None else max(
                    1600,
                    int(max((e["layout"]["x"] + e["layout"].get("width", 0) for e in ir.get("elements", []) if "layout" in e), default=1600) + 32),
                )
                all_warnings.extend(check_readability(ir, w_eff) + lint_geometry(ir, width=w_eff, height=height))
                svg_str = render_svg(ir, width=w_eff, height=height, show_title=show_title, theme_dict=theme_dict)
                if len(loaded) == 1 and svg_out_p.suffix.lower() == ".svg":
                    dest = svg_out_p
                else:
                    dest_dir = svg_out_p if svg_out_p.suffix.lower() != ".svg" else svg_out_p.parent
                    stem = ir.get("id") or f"diagram_{idx}"
                    dest = dest_dir / f"{stem}.svg"
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_text(svg_str, encoding="utf-8")
                svg_files.append(str(dest))
            outputs["svg_files"] = svg_files

        # 2. Native editable 16:9 PPTX output
        if pptx_output is not None:
            pptx_out_p = Path(pptx_output)
            prs = Presentation()
            prs.slide_width = Inches(SLIDE_W_IN)
            prs.slide_height = Inches(SLIDE_H_IN)
            tpl_path = Path(template) if template else None

            for ir, base_dir in loaded:
                target_slide = None
                box = manual_box
                if tpl_path is not None:
                    new_title = ir.get("title") if update_title else None
                    target_slide, box = create_slide_from_live_template(
                        prs,
                        template_path=tpl_path,
                        template_slide_1based=template_slide,
                        new_title=new_title,
                        manual_safe_area=manual_box,
                    )
                render_ir_to_slide(
                    prs,
                    ir,
                    width=width,
                    height=height,
                    show_title=show_title,
                    base_dir=base_dir,
                    theme_dict=theme_dict,
                    target_slide=target_slide,
                    safe_area=box,
                )

            pptx_out_p.parent.mkdir(parents=True, exist_ok=True)
            prs.save(str(pptx_out_p))
            outputs["pptx_file"] = str(pptx_out_p)
            outputs["slide_count"] = len(loaded)

        # Deduplicate warnings while preserving order
        dedup_warnings = list(dict.fromkeys(all_warnings))
        return _ok(
            {
                "theme": theme_dict.get("name", theme),
                "diagram_count": len(loaded),
                **outputs,
            },
            warnings=dedup_warnings,
        )
    except Exception as exc:
        return _err(str(exc))


def preview_diagram(
    input_path: str | Path,
    output_dir: str | Path | None = None,
    dpi: int = 140,
) -> dict[str, Any]:
    """Render a .pptx or .svg file into PNG preview image(s) for visual QA."""
    try:
        src = Path(input_path)
        if not src.exists():
            return _err(f"Input file not found: {src}")

        out_dir = Path(output_dir) if output_dir else src.parent / f"{src.stem}_preview"
        out_dir.mkdir(parents=True, exist_ok=True)
        ext = src.suffix.lower()

        if ext == ".pptx":
            soffice = _find_soffice()
            if not soffice:
                return _err(
                    "LibreOffice (soffice) is required to render .pptx previews locally. "
                    "Install via: brew install --cask libreoffice"
                )
            pdftoppm = shutil.which("pdftoppm")
            if not pdftoppm:
                return _err(
                    "pdftoppm (poppler) is required to rasterize PDF pages to PNG. "
                    "Install via: brew install poppler"
                )
            with tempfile.TemporaryDirectory() as td:
                res = subprocess.run(
                    [soffice, "--headless", "--convert-to", "pdf", "--outdir", td, str(src)],
                    capture_output=True,
                    text=True,
                )
                if res.returncode != 0:
                    return _err(f"LibreOffice PDF conversion failed: {res.stderr.strip()}")
                pdf_path = Path(td) / f"{src.stem}.pdf"
                if not pdf_path.exists():
                    return _err("LibreOffice succeeded but PDF output was not found.")
                prefix = out_dir / src.stem
                res2 = subprocess.run(
                    [pdftoppm, "-png", "-r", str(dpi), str(pdf_path), str(prefix)],
                    capture_output=True,
                    text=True,
                )
                if res2.returncode != 0:
                    return _err(f"pdftoppm failed: {res2.stderr.strip()}")
            pngs = sorted(str(p) for p in out_dir.glob(f"{src.stem}-*.png"))
            return _ok({"source": str(src), "png_files": pngs, "page_count": len(pngs)})

        if ext == ".svg":
            dest_png = out_dir / f"{src.stem}.png"
            rsvg = shutil.which("rsvg-convert")
            if rsvg:
                res = subprocess.run([rsvg, "-d", str(dpi), "-p", str(dpi), str(src), "-o", str(dest_png)], capture_output=True, text=True)
                if res.returncode == 0 and dest_png.exists():
                    return _ok({"source": str(src), "png_files": [str(dest_png)], "page_count": 1})
            ql = shutil.which("qlmanage")
            if ql:
                res = subprocess.run([ql, "-t", "-s", "1600", "-o", str(out_dir), str(src)], capture_output=True, text=True)
                ql_png = out_dir / f"{src.name}.png"
                if res.returncode == 0 and ql_png.exists():
                    ql_png.rename(dest_png)
                    return _ok({"source": str(src), "png_files": [str(dest_png)], "page_count": 1})
            return _err("No local SVG rasterizer found (tried rsvg-convert and macOS qlmanage).")

        return _err(f"Unsupported preview input format '{ext}'. Supported: .pptx, .svg.")
    except Exception as exc:
        return _err(str(exc))
