#!/usr/bin/env python3
"""Deterministic SVG renderer for Diagram IR (V0.1)."""

from __future__ import annotations

import argparse
import html
import json
from pathlib import Path
from typing import Any


THEMES: dict[str, dict[str, Any]] = {
    "enterprise_blue": {
        "canvas_bg": "#F8FAFC",
        "title_color": "#0F172A",
        "subtitle_color": "#64748B",
        "accent": "#2563EB",
        "arrow_color": "#334155",
        "containers": {
            "layer": {"fill": "#FFFFFF", "stroke": "#CBD5E1", "stroke_width": 1.5, "rx": 14, "title_color": "#0F172A"},
            "dashed_zone": {"fill": "#F0F7FF", "stroke": "#93C5FD", "stroke_width": 1.6, "dash": "7 5", "rx": 14, "title_color": "#1E3A8A"},
            "sub_group": {"fill": "#FFFFFF", "stroke": "#CBD5E1", "stroke_width": 1.3, "rx": 10, "title_color": "#1E293B"},
            "sidebar": {"fill": "#F1F5F9", "stroke": "#CBD5E1", "stroke_width": 1.5, "rx": 14, "title_color": "#0F172A"},
            "tech_layer": {"fill": "#F1F5F9", "stroke": "#CBD5E1", "stroke_width": 1.5, "rx": 14, "title_color": "#0F172A"},
        },
        "nodes": {
            "portal": {"fill": "#1E3A8A", "stroke": "#1E3A8A", "text": "#FFFFFF", "font_weight": "600", "rx": 8, "shadow": True},
            "standard": {"fill": "#EFF6FF", "stroke": "#BFDBFE", "text": "#1E3A8A", "font_weight": "500", "rx": 8, "shadow": False},
            "core_focus": {"fill": "url(#coreFocusGrad)", "stroke": "#1D4ED8", "ring": "#93C5FD", "text": "#FFFFFF", "font_weight": "700", "rx": 10, "shadow": True},
            "tech": {"fill": "#334155", "stroke": "#334155", "text": "#FFFFFF", "font_weight": "600", "rx": 8, "shadow": True},
            "external": {"fill": "#475569", "stroke": "#475569", "text": "#FFFFFF", "font_weight": "600", "rx": 8, "shadow": True},
            "object_tile": {"fill": "#F8FAFC", "stroke": "#E2E8F0", "text": "#1E293B", "font_weight": "600", "rx": 10, "shadow": False},
        },
    }
}

FONT_FAMILY = "'PingFang SC', 'Noto Sans CJK SC', 'Hiragino Sans GB', 'Microsoft YaHei', -apple-system, BlinkMacSystemFont, sans-serif"


def esc(text: str) -> str:
    return html.escape(text, quote=True)


def render_icon(icon_name: str, cx: float, cy: float, color: str = "#2563EB") -> str:
    """Render clean minimalist vector icons centered at (cx, cy) in a ~26x26 box."""
    x = cx - 13
    y = cy - 13
    if icon_name == "business":
        return (
            f'<g transform="translate({x:.1f},{y:.1f})" fill="none" stroke="{color}" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round">'
            '<rect x="2" y="4" width="22" height="18" rx="3"/>'
            '<line x1="2" y1="10" x2="24" y2="10"/>'
            f'<circle cx="6" cy="7" r="0.9" fill="{color}" stroke="none"/>'
            f'<circle cx="9.5" cy="7" r="0.9" fill="{color}" stroke="none"/>'
            '<line x1="7" y1="15" x2="19" y2="15"/>'
            '<line x1="7" y1="18.5" x2="14" y2="18.5"/>'
            '</g>'
        )
    if icon_name == "middleware":
        return (
            f'<g transform="translate({x:.1f},{y:.1f})" fill="none" stroke="{color}" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round">'
            '<polygon points="13,3 23,8 13,13 3,8"/>'
            '<polyline points="3,13 13,18 23,13"/>'
            '<polyline points="3,18 13,23 23,18"/>'
            '</g>'
        )
    if icon_name == "application":
        return (
            f'<g transform="translate({x:.1f},{y:.1f})" fill="none" stroke="{color}" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round">'
            '<rect x="3" y="3" width="8.5" height="8.5" rx="2"/>'
            '<rect x="14.5" y="3" width="8.5" height="8.5" rx="2"/>'
            '<rect x="3" y="14.5" width="8.5" height="8.5" rx="2"/>'
            '<rect x="14.5" y="14.5" width="8.5" height="8.5" rx="2" fill="#DBEAFE"/>'
            '</g>'
        )
    if icon_name == "database":
        return (
            f'<g transform="translate({x:.1f},{y:.1f})" fill="none" stroke="{color}" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round">'
            '<ellipse cx="13" cy="6.5" rx="8.5" ry="3.2"/>'
            '<path d="M4.5,6.5 V19.5 C4.5,21.3 8.3,22.7 13,22.7 C17.7,22.7 21.5,21.3 21.5,19.5 V6.5"/>'
            '<path d="M4.5,13 C4.5,14.8 8.3,16.2 13,16.2 C17.7,16.2 21.5,14.8 21.5,13"/>'
            '</g>'
        )
    if icon_name == "cloud":
        return (
            f'<g transform="translate({x:.1f},{y:.1f})" fill="none" stroke="{color}" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round">'
            '<path d="M7.5,20 H19 C21.8,20 24,17.9 24,15.3 C24,12.9 22.1,11 19.7,10.7 C19.1,7.3 16.1,4.8 12.6,4.8 C9.2,4.8 6.4,7.1 5.7,10.3 C3.6,10.8 2,12.6 2,14.9 C2,17.7 4.4,20 7.5,20 Z"/>'
            '</g>'
        )
    if icon_name == "vmware":
        return (
            f'<g transform="translate({x:.1f},{y:.1f})" fill="none" stroke="{color}" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round">'
            '<rect x="3" y="4" width="13" height="12" rx="2.5"/>'
            '<rect x="10" y="10" width="13" height="12" rx="2.5" fill="#F8FAFC"/>'
            '</g>'
        )
    return ""


def render_container(el: dict[str, Any], theme: dict[str, Any]) -> str:
    layout = el.get("layout", {})
    x, y, w, h = layout["x"], layout["y"], layout["width"], layout["height"]
    style = el.get("style", {})
    variant = style.get("variant", "layer")
    cfg = theme["containers"].get(variant, theme["containers"]["layer"])

    fill = style.get("fill", cfg["fill"])
    stroke = style.get("stroke", cfg["stroke"])
    sw = style.get("stroke_width", cfg["stroke_width"])
    rx = style.get("rx", cfg["rx"])
    dash = style.get("dash", cfg.get("dash"))
    dash_attr = f' stroke-dasharray="{dash}"' if dash else ""

    parts = [
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"{dash_attr}/>'
    ]

    label = el.get("label", "")
    ty = y + style.get("title_offset_y", 29)
    if style.get("accent_bar"):
        bar_color = style.get("accent_color", theme["accent"])
        parts.append(
            f'<rect x="{x + 1}" y="{ty - 16}" width="4" height="20" rx="2" fill="{bar_color}"/>'
        )

    if label:
        align = style.get("title_align", "left")
        title_color = style.get("title_color", cfg["title_color"])
        font_size = style.get("title_size", 15)
        if align == "center":
            tx = x + w / 2
            anchor = "middle"
        else:
            tx = x + (18 if not style.get("accent_bar") else 20)
            anchor = "start"
        parts.append(
            f'<text x="{tx}" y="{ty}" text-anchor="{anchor}" font-family="{FONT_FAMILY}" '
            f'font-size="{font_size}" font-weight="700" fill="{title_color}">{esc(label)}</text>'
        )

    return "\n  ".join(parts)


def render_node(el: dict[str, Any], theme: dict[str, Any]) -> str:
    layout = el.get("layout", {})
    x, y, w, h = layout["x"], layout["y"], layout["width"], layout["height"]
    style = el.get("style", {})
    variant = style.get("variant", "standard")
    cfg = theme["nodes"].get(variant, theme["nodes"]["standard"])

    fill = style.get("fill", cfg["fill"])
    stroke = style.get("stroke", cfg["stroke"])
    text_color = style.get("text_color", cfg["text"])
    fw = style.get("font_weight", cfg["font_weight"])
    rx = style.get("rx", cfg["rx"])
    font_size = style.get("font_size", 15 if variant != "core_focus" else 16)
    shadow_attr = ' filter="url(#cardShadow)"' if cfg.get("shadow") else ""

    parts: list[str] = []

    if cfg.get("ring"):
        parts.append(
            f'<rect x="{x - 4}" y="{y - 4}" width="{w + 8}" height="{h + 8}" rx="{rx + 3}" '
            f'fill="none" stroke="{cfg["ring"]}" stroke-width="2.5" opacity="0.9"/>'
        )

    parts.append(
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" '
        f'stroke="{stroke}" stroke-width="1.2"{shadow_attr}/>'
    )

    icon = style.get("icon")
    label = el.get("label", "")
    if icon:
        parts.append(render_icon(icon, x + w / 2, y + h * 0.37, color="#2563EB"))
        parts.append(
            f'<text x="{x + w / 2}" y="{y + h * 0.78}" text-anchor="middle" dominant-baseline="central" '
            f'font-family="{FONT_FAMILY}" font-size="{font_size}" font-weight="{fw}" fill="{text_color}">{esc(label)}</text>'
        )
    else:
        lines = label.split("\n")
        if len(lines) == 1:
            parts.append(
                f'<text x="{x + w / 2}" y="{y + h / 2}" text-anchor="middle" dominant-baseline="central" '
                f'font-family="{FONT_FAMILY}" font-size="{font_size}" font-weight="{fw}" fill="{text_color}">{esc(label)}</text>'
            )
        else:
            line_h = font_size * 1.32
            start_y = y + h / 2 - (len(lines) - 1) * line_h / 2
            for idx, line in enumerate(lines):
                parts.append(
                    f'<text x="{x + w / 2}" y="{start_y + idx * line_h}" text-anchor="middle" dominant-baseline="central" '
                    f'font-family="{FONT_FAMILY}" font-size="{font_size}" font-weight="{fw}" fill="{text_color}">{esc(line)}</text>'
                )

    badge = style.get("badge")
    if badge:
        bw = max(36, len(badge) * 14 + 14)
        bh = 20
        bx = x + w - bw - 8
        by = y - 10
        parts.append(
            f'<rect x="{bx}" y="{by}" width="{bw}" height="{bh}" rx="10" fill="#DBEAFE" stroke="#2563EB" stroke-width="1.1"/>'
        )
        parts.append(
            f'<text x="{bx + bw / 2}" y="{by + bh / 2}" text-anchor="middle" dominant-baseline="central" '
            f'font-family="{FONT_FAMILY}" font-size="11" font-weight="700" fill="#1D4ED8">{esc(badge)}</text>'
        )

    return "\n  ".join(parts)


def render_connector(el: dict[str, Any], theme: dict[str, Any]) -> str:
    layout = el.get("layout", {})
    x, y, w, h = layout["x"], layout["y"], layout["width"], layout["height"]
    style = el.get("style", {})
    kind = style.get("kind", "up_arrow")
    color = style.get("color", theme["arrow_color"])
    label = el.get("label", "")
    parts: list[str] = []

    if kind == "cycle":
        cx, cy = x + w / 2, y + h / 2
        rx, ry = w * 0.42, h * 0.34
        parts.append(
            f'<path d="M {cx - rx:.1f} {cy - 10:.1f} A {rx:.1f} {ry:.1f} 0 0 1 {cx + rx:.1f} {cy - 10:.1f}" '
            f'fill="none" stroke="{color}" stroke-width="2.4" stroke-linecap="round" marker-end="url(#arrowHead)"/>'
        )
        parts.append(
            f'<path d="M {cx + rx:.1f} {cy + 10:.1f} A {rx:.1f} {ry:.1f} 0 0 1 {cx - rx:.1f} {cy + 10:.1f}" '
            f'fill="none" stroke="{color}" stroke-width="2.4" stroke-linecap="round" marker-end="url(#arrowHead)"/>'
        )
        if label:
            parts.append(
                f'<text x="{cx}" y="{cy}" text-anchor="middle" dominant-baseline="central" '
                f'font-family="{FONT_FAMILY}" font-size="14" font-weight="700" fill="#1E3A8A">{esc(label)}</text>'
            )
    elif kind == "bidirectional_pair":
        cx = x + w / 2
        y1 = y + h * 0.24
        y2 = y + h * 0.76
        pad = 6
        parts.append(
            f'<line x1="{x + pad}" y1="{y1}" x2="{x + w - pad}" y2="{y1}" '
            f'stroke="{color}" stroke-width="2.4" stroke-linecap="round" marker-end="url(#arrowHead)"/>'
        )
        parts.append(
            f'<line x1="{x + w - pad}" y1="{y2}" x2="{x + pad}" y2="{y2}" '
            f'stroke="{color}" stroke-width="2.4" stroke-linecap="round" marker-end="url(#arrowHead)"/>'
        )
        if label:
            parts.append(
                f'<text x="{cx}" y="{y + h / 2}" text-anchor="middle" dominant-baseline="central" '
                f'font-family="{FONT_FAMILY}" font-size="13" font-weight="700" fill="#334155">{esc(label)}</text>'
            )
    elif kind == "up_arrow":
        cx = x + w / 2
        parts.append(
            f'<line x1="{cx}" y1="{y + h}" x2="{cx}" y2="{y + 4}" '
            f'stroke="{color}" stroke-width="3" stroke-linecap="round" marker-end="url(#arrowHeadLarge)"/>'
        )
    return "\n  ".join(parts)


def render_text(el: dict[str, Any], theme: dict[str, Any]) -> str:
    layout = el.get("layout", {})
    x, y = layout["x"], layout["y"]
    style = el.get("style", {})
    font_size = style.get("font_size", 14)
    fw = style.get("font_weight", "500")
    color = style.get("color", theme["subtitle_color"])
    anchor = style.get("anchor", "start")
    return (
        f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-family="{FONT_FAMILY}" '
        f'font-size="{font_size}" font-weight="{fw}" fill="{color}">{esc(el.get("label", ""))}</text>'
    )


def render_svg(ir: dict[str, Any], width: int = 1600, height: int | None = None, theme_name: str = "enterprise_blue", show_title: bool = False) -> str:
    theme = THEMES[theme_name]
    elements = ir.get("elements", [])

    containers = [e for e in elements if e["type"] == "container"]
    connectors = [e for e in elements if e["type"] == "connector"]
    nodes = [e for e in elements if e["type"] == "node"]
    texts = [e for e in elements if e["type"] == "text"]

    def container_order(el: dict[str, Any]) -> int:
        v = el.get("style", {}).get("variant", "layer")
        return 1 if v == "sub_group" else 0

    containers.sort(key=container_order)

    if height is None:
        max_bottom = max(
            (e["layout"]["y"] + e["layout"].get("height", 0) for e in elements if "layout" in e),
            default=858,
        )
        height = int(max_bottom + 32)

    title = ir.get("title", "Diagram")
    svg_lines = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        "  <defs>",
        '    <linearGradient id="coreFocusGrad" x1="0%" y1="0%" x2="100%" y2="100%">',
        '      <stop offset="0%" stop-color="#1D4ED8"/>',
        '      <stop offset="100%" stop-color="#2563EB"/>',
        "    </linearGradient>",
        '    <filter id="cardShadow" x="-8%" y="-12%" width="116%" height="132%">',
        '      <feDropShadow dx="0" dy="2" stdDeviation="3" flood-color="#0F172A" flood-opacity="0.10"/>',
        "    </filter>",
        '    <marker id="arrowHead" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6.5" markerHeight="6.5" orient="auto-start-reverse">',
        '      <path d="M 1 1.5 L 9 5 L 1 8.5 z" fill="#1E40AF"/>',
        "    </marker>",
        '    <marker id="arrowHeadLarge" viewBox="0 0 10 10" refX="7" refY="5" markerWidth="7.5" markerHeight="7.5" orient="auto">',
        '      <path d="M 1 1 L 9 5 L 1 9 z" fill="#334155"/>',
        "    </marker>",
        "  </defs>",
        f'  <rect width="{width}" height="{height}" fill="{theme["canvas_bg"]}"/>',
    ]
    if show_title and title:
        svg_lines.extend([
            f'  <rect x="48" y="34" width="6" height="30" rx="3" fill="{theme["accent"]}"/>',
            f'  <text x="66" y="57" font-family="{FONT_FAMILY}" font-size="25" font-weight="700" fill="{theme["title_color"]}">{esc(title)}</text>',
        ])

    for el in containers:
        svg_lines.append("  " + render_container(el, theme))
    for el in connectors:
        svg_lines.append("  " + render_connector(el, theme))
    for el in nodes:
        svg_lines.append("  " + render_node(el, theme))
    for el in texts:
        svg_lines.append("  " + render_text(el, theme))

    svg_lines.append("</svg>")
    return "\n".join(svg_lines) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description="Compile Diagram IR JSON to deterministic SVG.")
    parser.add_argument("input_ir", type=Path, help="Path to Diagram IR JSON file.")
    parser.add_argument("-o", "--output", type=Path, required=True, help="Output SVG file path.")
    parser.add_argument("--width", type=int, default=1600)
    parser.add_argument("--height", type=int, default=None)
    parser.add_argument("--show-title", action="store_true", help="Render diagram title inside canvas.")
    args = parser.parse_args()

    ir = json.loads(args.input_ir.read_text(encoding="utf-8"))
    svg = render_svg(ir, width=args.width, height=args.height, show_title=args.show_title)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(svg, encoding="utf-8")
    print(f"Rendered {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
