#!/usr/bin/env python3
"""Live-template slide chrome extractor, Safe Area calculator, and 4:3->16:9 adapter.

Designed for real-world enterprise decks that rarely have formal Slide Masters:
clones any finished reference slide, preserves its edge chrome (header bar, title,
company logo, footer, page number, full-bleed background), strips watermarks and
interior legacy diagram shapes, and computes a clean Safe Area for native diagrams.
"""

from __future__ import annotations

import copy
import re
from pathlib import Path
from typing import Any

from pptx import Presentation
from pptx.oxml.ns import qn
from pptx.util import Inches

WATERMARK_PATTERNS = (
    re.compile(r"(内部资料|机密|绝密|保密|严禁外传|仅供内部|草稿)", re.IGNORECASE),
    re.compile(r"\b(CONFIDENTIAL|INTERNAL\s*ONLY|DO\s*NOT\s*DISTRIBUTE|DRAFT)\b", re.IGNORECASE),
)


def _shape_text(shp: Any) -> str:
    if not getattr(shp, "has_text_frame", False):
        return ""
    try:
        return shp.text_frame.text.strip()
    except Exception:
        return ""


def is_watermark_shape(shp: Any, slide_w: float, slide_h: float) -> bool:
    """Detect diagonal, tiled, or confidential watermark shapes to exclude from chrome & diagrams."""
    rot = abs(float(getattr(shp, "rotation", 0.0) or 0.0)) % 360.0
    is_diagonal = (8.0 <= rot <= 82.0) or (98.0 <= rot <= 172.0) or (188.0 <= rot <= 262.0) or (278.0 <= rot <= 352.0)
    txt = _shape_text(shp)
    if is_diagonal and txt:
        return True
    if txt and any(pat.search(txt) for pat in WATERMARK_PATTERNS):
        # Only treat as watermark if rotated or large/centered/low-contrast text
        top_r = float(getattr(shp, "top", 0) or 0) / max(1.0, slide_h)
        if is_diagonal or (0.18 <= top_r <= 0.85):
            return True
    return False


def is_full_bleed_background(shp: Any, slide_w: float, slide_h: float) -> bool:
    """Return True if shape covers >= 82% of slide area (acts as slide background canvas)."""
    w = float(getattr(shp, "width", 0) or 0)
    h = float(getattr(shp, "height", 0) or 0)
    if w <= 0 or h <= 0:
        return False
    return (w * h) / max(1.0, slide_w * slide_h) >= 0.82


FOOTER_TEXT_PATTERN = re.compile(
    r"(^\d+(\s*/\s*\d+)?$|www\.|https?://|©|copyright|版权|有限公司|科技|集团|all\s+rights)",
    re.IGNORECASE,
)


def is_chrome_shape(shp: Any, slide_w: float, slide_h: float) -> bool:
    """Heuristic classifier for slide chrome (header bar, title, logo, footer, page number)."""
    if is_watermark_shape(shp, slide_w, slide_h):
        return False
    if is_full_bleed_background(shp, slide_w, slide_h):
        return True

    left = float(getattr(shp, "left", 0) or 0)
    top = float(getattr(shp, "top", 0) or 0)
    w = float(getattr(shp, "width", 0) or 0)
    h = float(getattr(shp, "height", 0) or 0)
    if w <= 0 or h <= 0:
        return False

    top_r = top / max(1.0, slide_h)
    bot_r = (top + h) / max(1.0, slide_h)
    left_r = left / max(1.0, slide_w)
    right_r = (left + w) / max(1.0, slide_w)
    h_r = h / max(1.0, slide_h)
    w_r = w / max(1.0, slide_w)
    stype = int(getattr(shp, "shape_type", 0) or 0)
    is_line = stype == 9  # MSO_SHAPE_TYPE.LINE
    is_pic = stype == 13  # MSO_SHAPE_TYPE.PICTURE
    txt = _shape_text(shp)

    # Lines / connectors are ONLY chrome if they are wide horizontal dividers or tall edge bars
    if is_line:
        if w_r >= 0.55 and h_r <= 0.025 and (bot_r <= 0.22 or top_r >= 0.88):
            return True
        if h_r >= 0.55 and w_r <= 0.025 and (left_r <= 0.03 or right_r >= 0.97):
            return True
        return False

    # Primary top header band (title, header banner, top-corner logo)
    if bot_r <= 0.135:
        return True
    # Secondary top header band (wide subtitle / full-width header bar / corner picture logo)
    if bot_r <= 0.20:
        if w_r >= 0.45:
            return True
        if is_pic and w_r <= 0.25 and (left_r <= 0.08 or right_r >= 0.92):
            return True
    # Thin wide horizontal accent/divider bar near top or bottom
    if h_r <= 0.03 and w_r >= 0.55 and (bot_r <= 0.22 or top_r >= 0.88):
        return True
    # Thin vertical edge accent bars pinned to left or right edge
    if w_r <= 0.03 and h_r >= 0.40 and (left_r <= 0.03 or right_r >= 0.97):
        return True
    # Corner logo picture near top corners (up to 22% height)
    if is_pic and bot_r <= 0.22 and w_r <= 0.25 and (left_r <= 0.08 or right_r >= 0.92):
        return True
    # Bottom footer zone (wide bar, semantic footer text, page number, or corner logo)
    if top_r >= 0.90:
        if w_r >= 0.40:
            return True
        if is_pic and (left_r <= 0.10 or right_r >= 0.90):
            return True
        if txt and FOOTER_TEXT_PATTERN.search(txt):
            return True
        if txt and top_r >= 0.92 and (left_r <= 0.08 or right_r >= 0.88):
            return True
    return False


def compute_safe_area_in(
    slide: Any,
    slide_w_emu: float,
    slide_h_emu: float,
    target_w_in: float,
    target_h_in: float,
) -> tuple[float, float, float, float]:
    """Compute interior Safe Area (x_in, y_in, w_in, h_in) clear of detected chrome."""
    scale_y = target_h_in / max(0.1, slide_h_emu / 914400.0)
    top_limit_in = 0.28
    bottom_limit_in = target_h_in - 0.28
    left_limit_in = 0.28
    right_limit_in = target_w_in - 0.28

    for shp in slide.shapes:
        if not is_chrome_shape(shp, slide_w_emu, slide_h_emu):
            continue
        if is_full_bleed_background(shp, slide_w_emu, slide_h_emu):
            continue
        top_emu = float(getattr(shp, "top", 0) or 0)
        h_emu = float(getattr(shp, "height", 0) or 0)
        left_emu = float(getattr(shp, "left", 0) or 0)
        w_emu = float(getattr(shp, "width", 0) or 0)
        bot_r = (top_emu + h_emu) / max(1.0, slide_h_emu)
        top_r = top_emu / max(1.0, slide_h_emu)
        w_r = w_emu / max(1.0, slide_w_emu)
        left_r = left_emu / max(1.0, slide_w_emu)

        if bot_r <= 0.24:
            cand_top = ((top_emu + h_emu) / 914400.0) * scale_y + 0.14
            top_limit_in = max(top_limit_in, cand_top)
        elif top_r >= 0.86:
            cand_bot = (top_emu / 914400.0) * scale_y - 0.12
            bottom_limit_in = min(bottom_limit_in, cand_bot)
        elif w_r <= 0.04 and left_r <= 0.04:
            cand_left = ((left_emu + w_emu) / 914400.0) + 0.14
            left_limit_in = max(left_limit_in, cand_left)

    # Guard against degenerate safe areas
    if bottom_limit_in - top_limit_in < target_h_in * 0.45:
        top_limit_in = 0.95
        bottom_limit_in = target_h_in - 0.35
    if right_limit_in - left_limit_in < target_w_in * 0.55:
        left_limit_in = 0.28
        right_limit_in = target_w_in - 0.28

    return (
        round(left_limit_in, 3),
        round(top_limit_in, 3),
        round(right_limit_in - left_limit_in, 3),
        round(bottom_limit_in - top_limit_in, 3),
    )


def _adapt_shape_geometry(
    shp: Any,
    old_w_emu: float,
    old_h_emu: float,
    new_w_emu: float,
    new_h_emu: float,
) -> None:
    """Edge-anchored 4:3 -> 16:9 adaptation without distorting logos or text boxes."""
    if abs(old_w_emu - new_w_emu) < 1000 and abs(old_h_emu - new_h_emu) < 1000:
        return

    scale_x = new_w_emu / max(1.0, old_w_emu)
    scale_y = new_h_emu / max(1.0, old_h_emu)

    left = float(getattr(shp, "left", 0) or 0)
    top = float(getattr(shp, "top", 0) or 0)
    w = float(getattr(shp, "width", 0) or 0)
    h = float(getattr(shp, "height", 0) or 0)
    if w <= 0 or h <= 0:
        return

    w_r = w / max(1.0, old_w_emu)
    cx_r = (left + w / 2.0) / max(1.0, old_w_emu)

    # Full-bleed background or wide horizontal bar -> stretch width smoothly
    if w_r >= 0.72:
        shp.left = int(round(left * scale_x))
        shp.width = int(round(w * scale_x))
        shp.top = int(round(top * scale_y))
        shp.height = int(round(h * scale_y))
        return

    # Keep aspect ratio intact for logos, titles, badges, and page numbers
    shp.top = int(round(top * scale_y))
    shp.height = int(round(h * scale_y))
    shp.width = int(round(w * scale_y))

    left_r = left / max(1.0, old_w_emu)
    right_r = (left + w) / max(1.0, old_w_emu)
    if cx_r >= 0.65 or (right_r >= 0.88 and left_r > 0.25):
        # Right-anchored: preserve distance from right edge
        right_margin = old_w_emu - (left + w)
        shp.left = int(round(new_w_emu - right_margin - shp.width))
    elif cx_r <= 0.35 or (left_r <= 0.12 and right_r < 0.88):
        # Left-anchored (including wide top-left header titles): preserve left margin
        shp.left = int(round(left))
    else:
        # Center-anchored: preserve horizontal center
        shp.left = int(round((new_w_emu - shp.width) / 2.0))


def _copy_shape_to_slide(src_slide: Any, dst_slide: Any, shp: Any) -> Any:
    """Deep-copy a shape XML element (including embedded image blips) onto dst_slide."""
    el = copy.deepcopy(shp._element)

    # Re-bind any embedded image relationships (a:blip r:embed)
    blip_els = el.findall(".//" + qn("a:blip"))
    for blip in blip_els:
        r_embed = blip.get(qn("r:embed"))
        if r_embed and r_embed in src_slide.part.rels:
            rel = src_slide.part.rels[r_embed]
            try:
                img_blob = rel.target_part.blob
                import io
                _, new_rid = dst_slide.part.get_or_add_image_part(io.BytesIO(img_blob))
                blip.set(qn("r:embed"), new_rid)
            except Exception:
                pass

    dst_slide.shapes._spTree.append(el)
    return dst_slide.shapes[-1]


def _update_header_title(slide: Any, slide_h_emu: float, new_title: str) -> bool:
    """Replace text of the primary title box in the top header zone while keeping formatting."""
    if not new_title:
        return False
    best_shp = None
    best_score = -1.0
    for shp in slide.shapes:
        if not getattr(shp, "has_text_frame", False):
            continue
        top = float(getattr(shp, "top", 0) or 0)
        h = float(getattr(shp, "height", 0) or 0)
        if (top + h) / max(1.0, slide_h_emu) > 0.22:
            continue
        txt = _shape_text(shp)
        if not txt:
            continue
        # Estimate primary title by font size * text presence
        fs = 16.0
        for p in shp.text_frame.paragraphs:
            for r in p.runs:
                if r.font.size:
                    fs = max(fs, r.font.size.pt)
        score = fs * 10.0 + min(len(txt), 30)
        if score > best_score:
            best_score = score
            best_shp = shp

    if best_shp is None:
        return False

    tf = best_shp.text_frame
    if tf.paragraphs:
        p0 = tf.paragraphs[0]
        if p0.runs:
            p0.runs[0].text = new_title
            for extra_r in p0.runs[1:]:
                extra_r.text = ""
        else:
            p0.text = new_title
        # Clear any secondary paragraphs in the title box
        for extra_p in tf.paragraphs[1:]:
            for r in extra_p.runs:
                r.text = ""
    return True


def pick_default_template_slide_index(template_prs: Presentation) -> int:
    """Pick the best content slide index (0-based) to clone as live template chrome."""
    n = len(template_prs.slides)
    if n <= 1:
        return 0
    # If Slide 1 looks like a cover (few shapes, large centered text), prefer Slide 2
    s0 = template_prs.slides[0]
    slide_h = float(template_prs.slide_height or 1)
    has_header_bar = any(
        (float(getattr(shp, "top", 0) or 0) + float(getattr(shp, "height", 0) or 0)) / slide_h <= 0.19
        and float(getattr(shp, "width", 0) or 0) / float(template_prs.slide_width or 1) >= 0.5
        for shp in s0.shapes
    )
    return 0 if has_header_bar else 1


def create_slide_from_live_template(
    dst_prs: Presentation,
    template_path: Path,
    template_slide_1based: int | None = None,
    new_title: str | None = None,
    manual_safe_area: tuple[float, float, float, float] | None = None,
) -> tuple[Any, tuple[float, float, float, float]]:
    """Create a new slide in dst_prs by cloning chrome from a finished reference PPTX.

    Returns (new_slide, safe_area_in) where safe_area_in = (x_in, y_in, w_in, h_in).
    """
    src_prs = Presentation(str(template_path))
    if not src_prs.slides:
        raise ValueError(f"Template PPTX has no slides: {template_path}")

    if template_slide_1based is not None:
        idx = max(0, min(len(src_prs.slides) - 1, template_slide_1based - 1))
    else:
        idx = pick_default_template_slide_index(src_prs)

    src_slide = src_prs.slides[idx]
    old_w = float(src_prs.slide_width)
    old_h = float(src_prs.slide_height)
    new_w = float(dst_prs.slide_width)
    new_h = float(dst_prs.slide_height)

    dst_slide = dst_prs.slides.add_slide(dst_prs.slide_layouts[6])

    # Copy solid background fill if present on source slide
    try:
        if src_slide.background.fill.type == 1 and src_slide.background.fill.fore_color.rgb:
            dst_slide.background.fill.solid()
            dst_slide.background.fill.fore_color.rgb = src_slide.background.fill.fore_color.rgb
    except Exception:
        pass

    # Clone only chrome (and full-bleed background) shapes, adapting 4:3 -> 16:9 if needed
    for shp in src_slide.shapes:
        if not is_chrome_shape(shp, old_w, old_h):
            continue
        copied = _copy_shape_to_slide(src_slide, dst_slide, shp)
        _adapt_shape_geometry(copied, old_w, old_h, new_w, new_h)

    if new_title:
        _update_header_title(dst_slide, new_h, new_title)

    if manual_safe_area is not None:
        safe_area = manual_safe_area
    else:
        safe_area = compute_safe_area_in(
            src_slide,
            old_w,
            old_h,
            target_w_in=new_w / 914400.0,
            target_h_in=new_h / 914400.0,
        )

    return dst_slide, safe_area
