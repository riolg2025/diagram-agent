#!/usr/bin/env python3
"""Deterministic native editable PowerPoint (.pptx) renderer for Diagram IR."""

from __future__ import annotations

import argparse
import base64
import io
import json
import sys
from pathlib import Path
from typing import Any

from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.dml import MSO_LINE_DASH_STYLE
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.oxml.xmlchemy import OxmlElement
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from renderers.svg_renderer import check_readability, lint_geometry
from renderers.template_shell import create_slide_from_live_template
from renderers.themes import THEMES, derive_theme_from_hex, resolve_theme

SLIDE_W_IN = 13.333
SLIDE_H_IN = 7.5
SLIDE_PAD_IN = 0.28
PPT_FONT = "PingFang SC"


def parse_hex(color: str | None, fallback: str = "#1E3A8A") -> RGBColor:
    c = (color or "").strip()
    if not c or c.startswith("url("):
        c = fallback
    if c.startswith("#"):
        c = c[1:]
    if len(c) == 3:
        c = "".join(ch * 2 for ch in c)
    if len(c) != 6:
        c = fallback.lstrip("#")
    return RGBColor(int(c[0:2], 16), int(c[2:4], 16), int(c[4:6], 16))


def set_arrow_ends(connector: Any, head: bool = False, tail: bool = True) -> None:
    """Attach native PowerPoint triangle arrowheads to a connector line."""
    ln = connector.line._get_or_add_ln()
    if head:
        head_el = OxmlElement("a:headEnd")
        head_el.set("type", "triangle")
        head_el.set("w", "med")
        head_el.set("len", "med")
        ln.append(head_el)
    if tail:
        tail_el = OxmlElement("a:tailEnd")
        tail_el.set("type", "triangle")
        tail_el.set("w", "med")
        tail_el.set("len", "med")
        ln.append(tail_el)


def set_shape_rx(shape: Any, rx_px: float, w_px: float, h_px: float) -> None:
    """Adjust rounded-rectangle corner radius proportionally."""
    try:
        min_dim = max(1.0, min(w_px, h_px))
        ratio = max(0.0, min(0.5, rx_px / min_dim))
        if shape.adjustments and len(shape.adjustments) > 0:
            shape.adjustments[0] = ratio
    except Exception:
        pass


def style_text_frame(
    tf: Any,
    text: str,
    font_size_pt: float,
    color: RGBColor,
    bold: bool = False,
    align: PP_ALIGN = PP_ALIGN.CENTER,
    anchor: MSO_ANCHOR = MSO_ANCHOR.MIDDLE,
    margin_lr: float = 0.04,
    margin_tb: float = 0.02,
) -> None:
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = Inches(margin_lr)
    tf.margin_right = Inches(margin_lr)
    tf.margin_top = Inches(margin_tb)
    tf.margin_bottom = Inches(margin_tb)
    lines = text.split("\n")
    for idx, line in enumerate(lines):
        p = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
        p.alignment = align
        p.space_before = Pt(0)
        p.space_after = Pt(1.5 if idx < len(lines) - 1 else 0)
        run = p.add_run()
        run.text = line
        run.font.name = PPT_FONT
        run.font.size = Pt(max(7.0, font_size_pt))
        run.font.bold = bold
        run.font.color.rgb = color


class Mapper:
    """Maps Diagram IR pixel coordinates onto a 16:9 slide or custom Safe Area box (in inches)."""

    def __init__(
        self,
        ir_w: float,
        ir_h: float,
        box: tuple[float, float, float, float] | None = None,
    ) -> None:
        if box is not None:
            bx, by, avail_w, avail_h = box
        else:
            bx, by = SLIDE_PAD_IN, SLIDE_PAD_IN
            avail_w = SLIDE_W_IN - SLIDE_PAD_IN * 2
            avail_h = SLIDE_H_IN - SLIDE_PAD_IN * 2
        self.scale = min(avail_w / max(1.0, ir_w), avail_h / max(1.0, ir_h))
        self.ox = bx + (avail_w - ir_w * self.scale) / 2.0
        self.oy = by + (avail_h - ir_h * self.scale) / 2.0

    def x(self, px: float) -> int:
        return Inches(self.ox + px * self.scale)

    def y(self, py: float) -> int:
        return Inches(self.oy + py * self.scale)

    def w(self, pw: float) -> int:
        return Inches(max(0.01, pw * self.scale))

    def h(self, ph: float) -> int:
        return Inches(max(0.01, ph * self.scale))

    def pt(self, px_font: float) -> float:
        # 1 inch = 72 pt; scale px -> inches -> pt, slightly boosted for crisp PPT legibility
        return round(px_font * self.scale * 72.0 * 0.96, 1)


def add_connector_seg(
    slide: Any,
    m: Mapper,
    x1: float,
    y1: float,
    x2: float,
    y2: float,
    color: RGBColor,
    width_pt: float = 1.6,
    dashed: bool = False,
    head: bool = False,
    tail: bool = False,
) -> None:
    conn = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, m.x(x1), m.y(y1), m.x(x2), m.y(y2))
    conn.line.color.rgb = color
    conn.line.width = Pt(max(0.75, width_pt))
    if dashed:
        conn.line.dash_style = MSO_LINE_DASH_STYLE.DASH
    if head or tail:
        set_arrow_ends(conn, head=head, tail=tail)


def decode_image_bytes(href: str, base_dir: Path | None = None) -> bytes | None:
    if not href:
        return None
    if href.startswith("data:image/") and ";base64," in href:
        try:
            return base64.b64decode(href.split(";base64,", 1)[1])
        except Exception:
            return None
    p = Path(href)
    if not p.is_absolute() and base_dir is not None:
        p = base_dir / p
    if p.exists() and p.is_file():
        return p.read_bytes()
    return None


def render_container_pptx(slide: Any, m: Mapper, el: dict[str, Any], theme: dict[str, Any]) -> None:
    layout = el.get("layout", {})
    x, y, w, h = layout["x"], layout["y"], layout["width"], layout["height"]
    style = el.get("style", {})
    variant = style.get("variant", "layer")
    cfg = theme["containers"].get(variant, theme["containers"]["layer"])

    fill = parse_hex(style.get("fill", cfg["fill"]), "#FFFFFF")
    stroke = parse_hex(style.get("stroke", cfg["stroke"]), "#CBD5E1")
    sw = float(style.get("stroke_width", cfg["stroke_width"]))
    rx = float(style.get("rx", cfg["rx"]))
    dash = style.get("dash", cfg.get("dash"))

    box = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, m.x(x), m.y(y), m.w(w), m.h(h))
    box.shadow.inherit = False
    set_shape_rx(box, rx, w, h)
    box.fill.solid()
    box.fill.fore_color.rgb = fill
    box.line.color.rgb = stroke
    box.line.width = Pt(max(0.75, sw * 0.75))
    if dash:
        box.line.dash_style = MSO_LINE_DASH_STYLE.DASH

    if style.get("top_band_color"):
        bh = float(style.get("top_band_height", 44))
        band = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, m.x(x), m.y(y), m.w(w), m.h(bh))
        band.shadow.inherit = False
        band.fill.solid()
        band.fill.fore_color.rgb = parse_hex(style["top_band_color"], "#1E3A8A")
        band.line.fill.background()

    if style.get("left_band_color"):
        bw = float(style.get("left_band_width", 32))
        lband = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, m.x(x), m.y(y), m.w(bw), m.h(h))
        lband.shadow.inherit = False
        lband.fill.solid()
        lband.fill.fore_color.rgb = parse_hex(style["left_band_color"], "#1E3A8A")
        lband.line.fill.background()
        lb_text = style.get("left_band_label", "")
        if lb_text:
            tb = slide.shapes.add_textbox(m.x(x), m.y(y), m.w(bw), m.h(h))
            style_text_frame(
                tb.text_frame,
                "\n".join(list(lb_text)),
                m.pt(style.get("left_band_font_size", 13)),
                parse_hex(style.get("left_band_text_color", "#FFFFFF"), "#FFFFFF"),
                bold=True,
                align=PP_ALIGN.CENTER,
                anchor=MSO_ANCHOR.MIDDLE,
                margin_lr=0.01,
                margin_tb=0.02,
            )

    label = el.get("label", "")
    ty = float(style.get("title_offset_y", 29))
    if style.get("accent_bar"):
        bar = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, m.x(x + 2), m.y(y + ty - 16), m.w(5), m.h(20))
        bar.fill.solid()
        bar.fill.fore_color.rgb = parse_hex(style.get("accent_color", theme["accent"]), "#2563EB")
        bar.line.fill.background()

    if label:
        align_str = style.get("title_align", "left")
        t_color = parse_hex(style.get("title_color", cfg["title_color"]), "#0F172A")
        t_fs = float(style.get("title_size", 15))
        tx = x + (16 if not style.get("accent_bar") else 20)
        tw = max(40.0, w - (32 if align_str == "center" else 28))
        tb = slide.shapes.add_textbox(m.x(x + 16 if align_str == "center" else tx), m.y(y + ty - 18), m.w(tw), m.h(28))
        style_text_frame(
            tb.text_frame,
            label,
            m.pt(t_fs),
            t_color,
            bold=True,
            align=PP_ALIGN.CENTER if align_str == "center" else PP_ALIGN.LEFT,
            anchor=MSO_ANCHOR.MIDDLE,
            margin_lr=0.02,
            margin_tb=0.0,
        )


def render_node_pptx(
    slide: Any,
    m: Mapper,
    el: dict[str, Any],
    theme: dict[str, Any],
    base_dir: Path | None = None,
) -> None:
    layout = el.get("layout", {})
    x, y, w, h = layout["x"], layout["y"], layout["width"], layout["height"]
    style = el.get("style", {})
    variant = style.get("variant", "standard")
    cfg = theme["nodes"].get(variant, theme["nodes"]["standard"])

    fill_raw = style.get("fill", cfg["fill"])
    fill = parse_hex(theme.get("core_grad_start", "#1D4ED8") if str(fill_raw).startswith("url(") else fill_raw, "#EFF6FF")
    stroke = parse_hex(style.get("stroke", cfg["stroke"]), "#BFDBFE")
    text_color = parse_hex(style.get("text_color", cfg["text"]), "#1E3A8A")
    bold = str(style.get("font_weight", cfg["font_weight"])) in ("600", "700", "bold")
    rx = float(style.get("rx", cfg["rx"]))
    font_size = float(style.get("font_size", 15 if variant != "core_focus" else 16))
    shape_kind = style.get("shape", "rect")

    if cfg.get("ring"):
        ring = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, m.x(x - 4), m.y(y - 4), m.w(w + 8), m.h(h + 8))
        set_shape_rx(ring, rx + 3, w + 8, h + 8)
        ring.fill.background()
        ring.line.color.rgb = parse_hex(cfg["ring"], "#93C5FD")
        ring.line.width = Pt(1.8)

    if shape_kind == "image_card":
        cap = style.get("caption", el.get("label", ""))
        cap_h = 26.0 if cap else 0.0
        dark_cap = bool(style.get("dark_caption", False))
        card = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, m.x(x), m.y(y), m.w(w), m.h(h))
        set_shape_rx(card, rx, w, h)
        card.fill.solid()
        card.fill.fore_color.rgb = RGBColor(255, 255, 255)
        card.line.color.rgb = stroke
        card.line.width = Pt(1.0)

        img_bytes = decode_image_bytes(style.get("image_href", ""), base_dir=base_dir)
        if img_bytes:
            pad = 6.0
            iw = max(1.0, w - pad * 2)
            ih = max(1.0, h - cap_h - pad * 2)
            with Image.open(io.BytesIO(img_bytes)) as im:
                pw_img, ph_img = im.size
            ratio = min(iw / max(1, pw_img), ih / max(1, ph_img))
            dw, dh = pw_img * ratio, ph_img * ratio
            ox = x + pad + (iw - dw) / 2.0
            oy = y + pad + (ih - dh) / 2.0
            slide.shapes.add_picture(io.BytesIO(img_bytes), m.x(ox), m.y(oy), width=m.w(dw), height=m.h(dh))

        if cap:
            cy_bar = y + h - cap_h
            cbar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, m.x(x + 1), m.y(cy_bar), m.w(w - 2), m.h(cap_h - 1))
            cbar.fill.solid()
            cbar.fill.fore_color.rgb = parse_hex("#1E293B" if dark_cap else "#F1F5F9")
            cbar.line.fill.background()
            style_text_frame(
                cbar.text_frame,
                cap,
                m.pt(float(style.get("font_size", 11.5))),
                parse_hex("#FFFFFF" if dark_cap else "#334155"),
                bold=True,
                align=PP_ALIGN.CENTER,
                anchor=MSO_ANCHOR.MIDDLE,
            )
        return

    if shape_kind == "callout_card":
        accent_map = {
            "blue": ("#F0F7FF", "#93C5FD", "#1E3A8A", "#1D4ED8", "#1E293B"),
            "teal": ("#F0FDFA", "#5EEAD4", "#115E59", "#0F766E", "#134E4A"),
            "amber": ("#FFFBEB", "#FCD34D", "#92400E", "#D97706", "#78350F"),
            "slate": ("#F8FAFC", "#CBD5E1", "#0F172A", "#475569", "#334155"),
        }
        a_bg, a_stroke, a_title, a_badge, a_body = accent_map.get(
            style.get("accent_theme", "blue"), accent_map["blue"]
        )
        card = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, m.x(x), m.y(y), m.w(w), m.h(h))
        set_shape_rx(card, rx, w, h)
        card.fill.solid()
        card.fill.fore_color.rgb = parse_hex(style.get("fill", a_bg), a_bg)
        card.line.color.rgb = parse_hex(style.get("stroke", a_stroke), a_stroke)
        card.line.width = Pt(1.1)

        raw_lines = el.get("label", "").split("\n")
        title_txt = style.get("title", raw_lines[0] if raw_lines else "")
        body_lines = style.get("body_lines", raw_lines[1:] if len(raw_lines) > 1 else [])
        num = str(style.get("step_badge", style.get("num", ""))).strip()
        if num:
            circ = slide.shapes.add_shape(MSO_SHAPE.OVAL, m.x(x + 11), m.y(y + 13), m.w(22), m.h(22))
            circ.fill.solid()
            circ.fill.fore_color.rgb = parse_hex(style.get("step_badge_color", a_badge), a_badge)
            circ.line.fill.background()
            style_text_frame(circ.text_frame, num, m.pt(11.5), RGBColor(255, 255, 255), bold=True, margin_lr=0.0, margin_tb=0.0)
            tx = x + 38
        else:
            tx = x + 14

        tb_t = slide.shapes.add_textbox(m.x(tx), m.y(y + 10), m.w(max(20.0, w - (tx - x) - 10)), m.h(26))
        style_text_frame(
            tb_t.text_frame,
            title_txt,
            m.pt(float(style.get("title_size", 13.5))),
            parse_hex(style.get("title_color", a_title), a_title),
            bold=True,
            align=PP_ALIGN.LEFT,
            anchor=MSO_ANCHOR.MIDDLE,
            margin_lr=0.02,
            margin_tb=0.0,
        )
        if body_lines:
            tb_b = slide.shapes.add_textbox(m.x(x + 14), m.y(y + 38), m.w(max(20.0, w - 24)), m.h(max(16.0, h - 44)))
            style_text_frame(
                tb_b.text_frame,
                "\n".join(body_lines),
                m.pt(float(style.get("font_size", 12))),
                parse_hex(style.get("text_color", a_body), a_body),
                bold=False,
                align=PP_ALIGN.LEFT,
                anchor=MSO_ANCHOR.TOP,
                margin_lr=0.02,
                margin_tb=0.02,
            )
        return

    if shape_kind == "legend_box":
        card = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, m.x(x), m.y(y), m.w(w), m.h(h))
        set_shape_rx(card, rx, w, h)
        card.fill.solid()
        card.fill.fore_color.rgb = parse_hex(style.get("fill", theme.get("legend_fill", "#FFFFFF")), "#FFFFFF")
        card.line.color.rgb = parse_hex(style.get("stroke", theme.get("legend_stroke", "#CBD5E1")), "#CBD5E1")
        card.line.width = Pt(1.0)

        tb_t = slide.shapes.add_textbox(m.x(x + 14), m.y(y + 8), m.w(w - 24), m.h(24))
        style_text_frame(
            tb_t.text_frame,
            el.get("label", "图例"),
            m.pt(float(style.get("title_size", 12.5))),
            parse_hex(theme.get("legend_title", "#475569")),
            bold=True,
            align=PP_ALIGN.LEFT,
            margin_lr=0.02,
            margin_tb=0.0,
        )
        items = style.get("items", [])
        direction = style.get("direction", "vertical")
        item_fs = float(style.get("font_size", 12))
        for idx, it in enumerate(items):
            if direction == "horizontal" and items:
                col_w = (w - 32) / len(items)
                ix = x + 16 + idx * col_w
                iy = y + 42
                lw = max(40.0, col_w - 24)
            else:
                ix = x + 16
                iy = y + 40 + idx * 24
                lw = max(40.0, w - 48)
            sw_box = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, m.x(ix), m.y(iy), m.w(15), m.h(15))
            sw_box.fill.solid()
            sw_box.fill.fore_color.rgb = parse_hex(it.get("fill", "#EFF6FF"))
            sw_box.line.color.rgb = parse_hex(it.get("stroke", "#1D4ED8"))
            sw_box.line.width = Pt(1.0)
            tb_i = slide.shapes.add_textbox(m.x(ix + 21), m.y(iy - 4), m.w(lw), m.h(22))
            style_text_frame(
                tb_i.text_frame,
                it.get("label", ""),
                m.pt(item_fs),
                parse_hex(theme.get("legend_text", "#1E293B")),
                bold=False,
                align=PP_ALIGN.LEFT,
                margin_lr=0.01,
                margin_tb=0.0,
            )
        return

    if shape_kind == "diamond":
        shp = slide.shapes.add_shape(MSO_SHAPE.DIAMOND, m.x(x), m.y(y), m.w(w), m.h(h))
    elif shape_kind == "circle":
        shp = slide.shapes.add_shape(MSO_SHAPE.OVAL, m.x(x), m.y(y), m.w(w), m.h(h))
    elif shape_kind == "cylinder":
        shp = slide.shapes.add_shape(MSO_SHAPE.CAN, m.x(x), m.y(y), m.w(w), m.h(h))
    elif shape_kind == "pill":
        shp = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, m.x(x), m.y(y), m.w(w), m.h(h))
        set_shape_rx(shp, h / 2.0, w, h)
    else:
        shp = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, m.x(x), m.y(y), m.w(w), m.h(h))
        set_shape_rx(shp, rx, w, h)

    shp.shadow.inherit = bool(style.get("shadow", cfg.get("shadow", False)))
    shp.fill.solid()
    shp.fill.fore_color.rgb = fill
    shp.line.color.rgb = stroke
    shp.line.width = Pt(1.0)
    if style.get("dash"):
        shp.line.dash_style = MSO_LINE_DASH_STYLE.DASH

    label = el.get("label", "")
    if label:
        style_text_frame(shp.text_frame, label, m.pt(font_size), text_color, bold=bold)

    badge = style.get("badge")
    if badge:
        bw = max(36.0, len(str(badge)) * 14 + 14)
        bh = 20.0
        bx = x + w - bw - 8
        by = y - 10
        bshp = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, m.x(bx), m.y(by), m.w(bw), m.h(bh))
        set_shape_rx(bshp, bh / 2.0, bw, bh)
        bshp.fill.solid()
        bshp.fill.fore_color.rgb = parse_hex("#DBEAFE")
        bshp.line.color.rgb = parse_hex("#2563EB")
        bshp.line.width = Pt(0.9)
        style_text_frame(bshp.text_frame, str(badge), m.pt(11), parse_hex("#1D4ED8"), bold=True, margin_lr=0.01, margin_tb=0.0)

    step_badge = style.get("step_badge")
    if step_badge is not None and str(step_badge).strip():
        sb_pos = style.get("step_badge_pos", "top_right")
        sb_color = parse_hex(style.get("step_badge_color", "#1D4ED8"), "#1D4ED8")
        if sb_pos == "top_left":
            scx, scy = x + 6, y + 2
        elif sb_pos == "top_center":
            scx, scy = x + w / 2.0, y
        else:
            scx, scy = x + w - 6, y + 2
        circ = slide.shapes.add_shape(MSO_SHAPE.OVAL, m.x(scx - 12), m.y(scy - 12), m.w(24), m.h(24))
        circ.fill.solid()
        circ.fill.fore_color.rgb = sb_color
        circ.line.color.rgb = RGBColor(255, 255, 255)
        circ.line.width = Pt(1.5)
        style_text_frame(circ.text_frame, str(step_badge), m.pt(12), RGBColor(255, 255, 255), bold=True, margin_lr=0.0, margin_tb=0.0)


def render_connector_pptx(slide: Any, m: Mapper, el: dict[str, Any], theme: dict[str, Any]) -> None:
    layout = el.get("layout", {})
    x, y, w, h = layout.get("x", 0), layout.get("y", 0), layout.get("width", 0), layout.get("height", 0)
    style = el.get("style", {})
    kind = style.get("kind", "up_arrow")
    color = parse_hex(style.get("color", theme["arrow_color"]), "#334155")
    label = el.get("label", "")

    if kind == "polyline":
        pts = style.get("points", [])
        if len(pts) >= 2:
            dashed = bool(style.get("dashed", False))
            sw = float(style.get("stroke_width", 2.2)) * 0.75
            bidir = bool(style.get("bidirectional", False))
            no_arrow = bool(style.get("no_arrow", False))
            n_segs = len(pts) - 1
            for idx in range(n_segs):
                p1, p2 = pts[idx], pts[idx + 1]
                add_connector_seg(
                    slide,
                    m,
                    float(p1[0]),
                    float(p1[1]),
                    float(p2[0]),
                    float(p2[1]),
                    color=color,
                    width_pt=sw,
                    dashed=dashed,
                    head=(bidir and idx == 0),
                    tail=(not no_arrow and idx == n_segs - 1),
                )
            if label:
                lp = style.get("label_pos")
                lx, ly = (lp[0], lp[1]) if lp else ((pts[0][0] + pts[-1][0]) / 2.0, (pts[0][1] + pts[-1][1]) / 2.0)
                fs = float(style.get("font_size", 13))
                lines = label.split("\n")
                min_line_w = max(sum(fs * (1.28 if ord(ch) > 127 else 0.72) for ch in l) for l in lines) + 24
                pw = max(float(style.get("label_width") or 0.0), min_line_w, 40.0)
                ph = len(lines) * (fs * 1.45) + 10
                pill = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, m.x(lx - pw / 2), m.y(ly - ph / 2), m.w(pw), m.h(ph))
                pill.shadow.inherit = False
                set_shape_rx(pill, 8.0, pw, ph)
                pill.fill.solid()
                pill.fill.fore_color.rgb = parse_hex(style.get("pill_fill", theme.get("pill_fill", "#FFFFFF")), "#FFFFFF")
                pill.line.color.rgb = parse_hex(style.get("pill_stroke", theme.get("pill_stroke", "#CBD5E1")), "#CBD5E1")
                pill.line.width = Pt(1.0)
                style_text_frame(
                    pill.text_frame,
                    label,
                    m.pt(fs),
                    parse_hex(style.get("pill_text_color", theme.get("pill_text", "#334155")), "#334155"),
                    bold=True,
                    margin_lr=0.01,
                    margin_tb=0.0,
                )
    elif kind == "span_bar":
        bar = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, m.x(x), m.y(y), m.w(w), m.h(h))
        set_shape_rx(bar, float(style.get("rx", min(8.0, h / 2.0))), w, h)
        bar.fill.solid()
        bar.fill.fore_color.rgb = parse_hex(style.get("fill", "#EFF6FF"), "#EFF6FF")
        bar.line.color.rgb = parse_hex(style.get("stroke", "#93C5FD"), "#93C5FD")
        bar.line.width = Pt(1.0)
        if label:
            style_text_frame(
                bar.text_frame,
                label,
                m.pt(float(style.get("font_size", 12))),
                parse_hex(style.get("text_color", "#1E3A8A"), "#1E3A8A"),
                bold=True,
            )
    elif kind == "up_arrow":
        cx = x + w / 2.0
        add_connector_seg(slide, m, cx, y + h, cx, y + 4, color=color, width_pt=2.2, tail=True)
    elif kind == "bidirectional_pair":
        y1, y2 = y + h * 0.24, y + h * 0.76
        pad = 6.0
        add_connector_seg(slide, m, x + pad, y1, x + w - pad, y1, color=color, width_pt=1.8, tail=True)
        add_connector_seg(slide, m, x + w - pad, y2, x + pad, y2, color=color, width_pt=1.8, tail=True)
        if label:
            tb = slide.shapes.add_textbox(m.x(x), m.y(y + h * 0.3), m.w(w), m.h(h * 0.4))
            style_text_frame(tb.text_frame, label, m.pt(13), parse_hex(theme["title_color"]), bold=True)
    elif kind == "cycle":
        y1, y2 = y + h * 0.25, y + h * 0.75
        add_connector_seg(slide, m, x + w * 0.12, y1, x + w * 0.88, y1, color=color, width_pt=1.8, tail=True)
        add_connector_seg(slide, m, x + w * 0.88, y2, x + w * 0.12, y2, color=color, width_pt=1.8, tail=True)
        if label:
            tb = slide.shapes.add_textbox(m.x(x), m.y(y + h * 0.32), m.w(w), m.h(h * 0.36))
            style_text_frame(tb.text_frame, label, m.pt(14), parse_hex(theme["title_color"]), bold=True)
    elif kind == "bracket":
        bx = x + w - 4
        arm = 16.0
        add_connector_seg(slide, m, bx, y + 2, bx - arm, y + 2, color=color, width_pt=2.0)
        add_connector_seg(slide, m, bx - arm, y + 2, bx - arm, y + h - 2, color=color, width_pt=2.0)
        add_connector_seg(slide, m, bx - arm, y + h - 2, bx, y + h - 2, color=color, width_pt=2.0)
        if label:
            tb = slide.shapes.add_textbox(m.x(x), m.y(y), m.w(max(20.0, w - arm - 10)), m.h(h))
            style_text_frame(tb.text_frame, label, m.pt(float(style.get("font_size", 18))), parse_hex(theme["title_color"]), bold=True)


def render_text_pptx(slide: Any, m: Mapper, el: dict[str, Any], theme: dict[str, Any]) -> None:
    layout = el.get("layout", {})
    x, y = layout["x"], layout["y"]
    style = el.get("style", {})
    fs = float(style.get("font_size", 14))
    bold = str(style.get("font_weight", "500")) in ("600", "700", "bold")
    color = parse_hex(style.get("color", theme["subtitle_color"]), "#64748B")
    anchor = style.get("anchor", "start")
    label = el.get("label", "")
    est_w = max(80.0, len(label) * fs * 1.15 + 24)
    if anchor == "middle":
        bx, align = x - est_w / 2.0, PP_ALIGN.CENTER
    elif anchor == "end":
        bx, align = x - est_w, PP_ALIGN.RIGHT
    else:
        bx, align = x, PP_ALIGN.LEFT
    tb = slide.shapes.add_textbox(m.x(bx), m.y(y - fs), m.w(est_w), m.h(fs * 1.8))
    style_text_frame(tb.text_frame, label, m.pt(fs), color, bold=bold, align=align, margin_lr=0.01, margin_tb=0.0)


def render_ir_to_slide(
    prs: Presentation,
    ir: dict[str, Any],
    width: int | None = None,
    height: int | None = None,
    theme_name: str = "enterprise_blue",
    show_title: bool = False,
    base_dir: Path | None = None,
    theme_dict: dict[str, Any] | None = None,
    target_slide: Any = None,
    safe_area: tuple[float, float, float, float] | None = None,
) -> None:
    theme = theme_dict if theme_dict is not None else THEMES[theme_name]
    elements = ir.get("elements", [])

    if width is None:
        min_left = min(
            (e["layout"]["x"] for e in elements if "layout" in e and "x" in e["layout"]),
            default=32,
        )
        max_right = max(
            (e["layout"]["x"] + e["layout"].get("width", 0) for e in elements if "layout" in e and "x" in e["layout"]),
            default=1600,
        )
        if safe_area is not None:
            width = max(600, int(max_right + max(24, min_left)))
        else:
            width = max(1600, int(max_right + 32))
    if height is None:
        max_bottom = max(
            (e["layout"]["y"] + e["layout"].get("height", 0) for e in elements if "layout" in e),
            default=858,
        )
        height = int(max_bottom + 32)

    for w_msg in check_readability(ir, width) + lint_geometry(ir, width=width, height=height):
        print(w_msg, file=sys.stderr)

    if target_slide is not None:
        slide = target_slide
    else:
        slide = prs.slides.add_slide(prs.slide_layouts[6])
        bg_fill = slide.background.fill
        bg_fill.solid()
        bg_fill.fore_color.rgb = parse_hex(theme["canvas_bg"], "#F8FAFC")

    m = Mapper(float(width), float(height), box=safe_area)

    if show_title and ir.get("title"):
        bar = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, m.x(48), m.y(34), m.w(6), m.h(30))
        bar.fill.solid()
        bar.fill.fore_color.rgb = parse_hex(theme["accent"], "#2563EB")
        bar.line.fill.background()
        tb = slide.shapes.add_textbox(m.x(64), m.y(30), m.w(width - 120), m.h(38))
        style_text_frame(tb.text_frame, ir["title"], m.pt(25), parse_hex(theme["title_color"]), bold=True, align=PP_ALIGN.LEFT)

    containers = [e for e in elements if e["type"] == "container"]
    nodes = [e for e in elements if e["type"] == "node"]
    connectors = [e for e in elements if e["type"] == "connector"]
    texts = [e for e in elements if e["type"] == "text"]

    containers.sort(key=lambda el: int(el.get("style", {}).get("z_index", 1 if el.get("style", {}).get("variant") == "sub_group" else 0)))

    for el in containers:
        render_container_pptx(slide, m, el, theme)
    for el in nodes:
        render_node_pptx(slide, m, el, theme, base_dir=base_dir)
    for el in connectors:
        render_connector_pptx(slide, m, el, theme)
    for el in texts:
        render_text_pptx(slide, m, el, theme)


def main() -> int:
    parser = argparse.ArgumentParser(description="Compile one or more Diagram IR JSON files into an editable PowerPoint (.pptx).")
    parser.add_argument("input_irs", nargs="+", type=Path, help="Path(s) to Diagram IR JSON file(s); each becomes one slide.")
    parser.add_argument("-o", "--output", type=Path, required=True, help="Output .pptx file path.")
    parser.add_argument("--width", type=int, default=None, help="Optional fixed IR canvas width (default: auto-fit >= 1600).")
    parser.add_argument("--height", type=int, default=None, help="Optional fixed IR canvas height.")
    parser.add_argument("--show-title", action="store_true", help="Render diagram title inside slide canvas.")
    parser.add_argument("--theme", type=str, default="enterprise_blue", help="Theme preset: enterprise_blue, consult_minimal, industrial_teal, dark_exec.")
    parser.add_argument("--theme-file", type=Path, default=None, help="Path to custom theme JSON file.")
    parser.add_argument("--brand-color", type=str, default=None, help="Derive safe theme from hex color (e.g. '#C8102E' or '#C8102E,#0F766E').")
    parser.add_argument("--brand-logo", type=Path, default=None, help="Derive safe theme from a brand Logo image.")
    parser.add_argument("--section-accent", type=str, default=None, help="Optional per-section accent hex override.")
    parser.add_argument("--template", type=Path, default=None, help="Finished reference PPTX to clone chrome/header/logo from.")
    parser.add_argument("--template-slide", type=int, default=None, help="1-based slide index in --template to clone (default: auto).")
    parser.add_argument("--safe-area", type=str, default=None, help="Optional manual Safe Area 'x,y,w,h' in inches (or 0..1 ratios).")
    parser.add_argument("--update-title", action="store_true", help="Update cloned template header title to each IR's title.")
    args = parser.parse_args()

    theme_dict = resolve_theme(
        theme_name=args.theme,
        theme_file=args.theme_file,
        brand_color=args.section_accent or args.brand_color,
        brand_logo=args.brand_logo if not args.section_accent else None,
    )

    manual_box: tuple[float, float, float, float] | None = None
    if args.safe_area:
        vals = [float(v.strip()) for v in args.safe_area.split(",")]
        if len(vals) != 4:
            raise ValueError("--safe-area must have 4 comma-separated numbers: x,y,w,h")
        if all(v <= 1.0 for v in vals):
            manual_box = (vals[0] * SLIDE_W_IN, vals[1] * SLIDE_H_IN, vals[2] * SLIDE_W_IN, vals[3] * SLIDE_H_IN)
        else:
            manual_box = (vals[0], vals[1], vals[2], vals[3])

    prs = Presentation()
    prs.slide_width = Inches(SLIDE_W_IN)
    prs.slide_height = Inches(SLIDE_H_IN)

    for ir_path in args.input_irs:
        ir = json.loads(ir_path.read_text(encoding="utf-8"))
        if "elements" not in ir and isinstance(ir.get("diagram_ir"), dict):
            ir = ir["diagram_ir"]
        target_slide = None
        safe_area = manual_box
        if args.template is not None:
            new_title = ir.get("title") if args.update_title else None
            target_slide, safe_area = create_slide_from_live_template(
                prs,
                template_path=args.template,
                template_slide_1based=args.template_slide,
                new_title=new_title,
                manual_safe_area=manual_box,
            )
        render_ir_to_slide(
            prs,
            ir,
            width=args.width,
            height=args.height,
            show_title=args.show_title,
            base_dir=ir_path.parent,
            theme_dict=theme_dict,
            target_slide=target_slide,
            safe_area=safe_area,
        )

    args.output.parent.mkdir(parents=True, exist_ok=True)
    prs.save(str(args.output))
    print(f"Rendered {len(args.input_irs)} slide(s) to {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
