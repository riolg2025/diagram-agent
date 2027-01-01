#!/usr/bin/env python3
"""Unified ingress adapter for messy real-world inputs (.pptx, legacy .ppt, .pdf, images).

Normalizes all supported formats into the same per-page evidence + triage JSON report
so downstream confirmation and diagram reconstruction work identically regardless of source.
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools.extract_ppt_evidence import WATERMARK_PATTERNS, analyze_slide, emu_to_in, print_summary


IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".webp", ".bmp", ".tif", ".tiff"}


def _find_soffice() -> str | None:
    for cand in ("soffice", "libreoffice", "/Applications/LibreOffice.app/Contents/MacOS/soffice"):
        found = shutil.which(cand) if not cand.startswith("/") else (cand if Path(cand).exists() else None)
        if found:
            return found
    return None


def _convert_legacy_ppt_to_pptx(ppt_path: Path, out_dir: Path) -> Path:
    soffice = _find_soffice()
    if not soffice:
        raise RuntimeError(
            "检测到老版本 .ppt 文件，但本机未找到 LibreOffice（soffice）。"
            "请安装 LibreOffice（brew install --cask libreoffice）或在 PowerPoint 中另存为 .pptx 后重试。"
        )
    cmd = [soffice, "--headless", "--convert-to", "pptx", "--outdir", str(out_dir), str(ppt_path)]
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        raise RuntimeError(f"LibreOffice 转换 .ppt 失败：{res.stderr.strip()}")
    converted = out_dir / f"{ppt_path.stem}.pptx"
    if not converted.exists():
        raise RuntimeError(f"未找到转换后的文件：{converted}")
    return converted


def ingest_pptx(pptx_path: Path, slide_filter: int | None = None) -> dict[str, Any]:
    from pptx import Presentation

    prs = Presentation(str(pptx_path))
    slide_w = emu_to_in(prs.slide_width)
    slide_h = emu_to_in(prs.slide_height)
    ratio = slide_w / max(0.1, slide_h)
    aspect_label = "16:9" if abs(ratio - 16 / 9) < 0.08 else ("4:3" if abs(ratio - 4 / 3) < 0.08 else f"{ratio:.2f}:1")

    slides_out = []
    for idx, slide in enumerate(prs.slides, 1):
        if slide_filter is not None and idx != slide_filter:
            continue
        slides_out.append(analyze_slide(slide, idx, slide_w, slide_h, pptx_path.name, pptx_path=pptx_path))

    return {
        "source_file": pptx_path.name,
        "source_type": "pptx",
        "slide_count": len(prs.slides),
        "slide_size_in": {"width": slide_w, "height": slide_h},
        "aspect_ratio": aspect_label,
        "slides": slides_out,
    }


def ingest_pdf(pdf_path: Path, slide_filter: int | None = None) -> dict[str, Any]:
    pages_text: list[str] = []
    page_sizes: list[tuple[float, float]] = []

    try:
        from pypdf import PdfReader
        reader = PdfReader(str(pdf_path))
        for page in reader.pages:
            raw_t = page.extract_text() or ""
            # Filter obvious watermark lines
            clean_lines = [
                ln.strip() for ln in raw_t.splitlines()
                if ln.strip() and not any(pat.search(ln) for pat in WATERMARK_PATTERNS)
            ]
            pages_text.append("\n".join(clean_lines))
            mb = page.mediabox
            page_sizes.append((round(float(mb.width) / 72.0, 2), round(float(mb.height) / 72.0, 2)))
    except ImportError:
        pages_text = [""]
        page_sizes = [(13.333, 7.5)]

    slides_out = []
    for idx, (txt, (pw, ph)) in enumerate(zip(pages_text, page_sizes), 1):
        if slide_filter is not None and idx != slide_filter:
            continue
        first_line = txt.splitlines()[0][:40] if txt else ""
        slides_out.append({
            "slide_number": idx,
            "slide_title": first_line,
            "mode": "screenshot_dominant",
            "triage": "diagram_reconstruct",
            "stats": {
                "evidence_count": 1 if txt else 0,
                "text_count": len(txt.splitlines()) if txt else 0,
                "large_screenshots": 1,
                "watermarks_ignored": 0,
                "health_warnings": 1,
            },
            "health_checks": [{
                "kind": "pdf_page_visual_input",
                "severity": "high",
                "message": "来源为 PDF 页面，建议渲染为高清图后结合视觉识别与提取文字进行结构确认（自动忽略水印）。",
                "evidence_ids": [],
            }],
            "evidence": ([{"id": f"e-p{idx}-001", "type": "context", "source": "pdf_text", "content": txt[:1500], "confidence": 0.88}] if txt else []),
        })

    w0, h0 = page_sizes[0] if page_sizes else (13.333, 7.5)
    ratio = w0 / max(0.1, h0)
    aspect_label = "16:9" if abs(ratio - 16 / 9) < 0.08 else ("4:3" if abs(ratio - 4 / 3) < 0.08 else f"{ratio:.2f}:1")

    return {
        "source_file": pdf_path.name,
        "source_type": "pdf",
        "slide_count": len(pages_text),
        "slide_size_in": {"width": w0, "height": h0},
        "aspect_ratio": aspect_label,
        "slides": slides_out,
    }


def ingest_images(image_paths: list[Path]) -> dict[str, Any]:
    slides_out = []
    w0, h0 = 1600, 900
    for idx, img_p in enumerate(image_paths, 1):
        with Image.open(img_p) as im:
            iw, ih = im.size
        if idx == 1:
            w0, h0 = iw, ih
        slides_out.append({
            "slide_number": idx,
            "slide_title": img_p.stem,
            "mode": "screenshot_dominant",
            "triage": "diagram_reconstruct",
            "stats": {
                "evidence_count": 1,
                "text_count": 0,
                "large_screenshots": 1,
                "watermarks_ignored": 0,
                "health_warnings": 1,
            },
            "health_checks": [{
                "kind": "standalone_image_input",
                "severity": "high",
                "message": f"来源为独立图片（{img_p.name}，{iw}x{ih}px），请结合视觉识别提取结构与连线，并忽略斜向/半透明水印。",
                "evidence_ids": [f"e-img-{idx:03d}"],
            }],
            "evidence": [{
                "id": f"e-img-{idx:03d}",
                "type": "shape",
                "source": "image_file",
                "content": {"file": str(img_p), "width_px": iw, "height_px": ih},
                "confidence": 0.99,
            }],
        })

    ratio = w0 / max(1, h0)
    aspect_label = "16:9" if abs(ratio - 16 / 9) < 0.08 else ("4:3" if abs(ratio - 4 / 3) < 0.08 else f"{ratio:.2f}:1")
    return {
        "source_file": image_paths[0].name if len(image_paths) == 1 else f"{len(image_paths)} images",
        "source_type": "image",
        "slide_count": len(image_paths),
        "slide_size_in": {"width": round(w0 / 96.0, 2), "height": round(h0 / 96.0, 2)},
        "aspect_ratio": aspect_label,
        "slides": slides_out,
    }


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Unified ingress adapter for .pptx, legacy .ppt, .pdf, and standalone images."
    )
    parser.add_argument("inputs", nargs="+", type=Path, help="Input file(s): .pptx, .ppt, .pdf, or image(s).")
    parser.add_argument("--slide", type=int, default=None, help="Optional 1-based page/slide number filter.")
    parser.add_argument("-o", "--output", type=Path, default=None, help="Optional output JSON evidence report path.")
    args = parser.parse_args()

    first = args.inputs[0]
    ext = first.suffix.lower()

    if len(args.inputs) > 1 or ext in IMAGE_EXTS:
        report = ingest_images([p for p in args.inputs if p.suffix.lower() in IMAGE_EXTS])
    elif ext == ".pptx":
        report = ingest_pptx(first, slide_filter=args.slide)
    elif ext == ".ppt":
        with tempfile.TemporaryDirectory() as td:
            converted = _convert_legacy_ppt_to_pptx(first, Path(td))
            report = ingest_pptx(converted, slide_filter=args.slide)
            report["source_file"] = first.name
            report["source_type"] = "legacy_ppt"
    elif ext == ".pdf":
        report = ingest_pdf(first, slide_filter=args.slide)
    else:
        raise ValueError(f"Unsupported input format: {ext} (supported: .pptx, .ppt, .pdf, png/jpg/webp)")

    print_summary(report)
    print(f"\n输入类型：{report.get('source_type')} | 画布比例：{report.get('aspect_ratio')}")

    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"已保存统一证据清单：{args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
