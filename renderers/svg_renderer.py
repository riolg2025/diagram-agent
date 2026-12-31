#!/usr/bin/env python3
"""Deterministic SVG renderer for Diagram IR (V0.1)."""

from __future__ import annotations

import argparse
import html
import json
import sys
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
            "band_blue": {"fill": "#F0F7FF", "stroke": "#BFDBFE", "stroke_width": 1.5, "rx": 12, "title_color": "#1E3A8A"},
            "band_slate": {"fill": "#F8FAFC", "stroke": "#CBD5E1", "stroke_width": 1.5, "rx": 12, "title_color": "#0F172A"},
            "band_teal": {"fill": "#F0FDFA", "stroke": "#99F6E4", "stroke_width": 1.5, "rx": 12, "title_color": "#115E59"},
            "band_indigo": {"fill": "#EEF2FF", "stroke": "#C7D2FE", "stroke_width": 1.5, "rx": 12, "title_color": "#312E81"},
            "channel_bar": {"fill": "#0F766E", "stroke": "#0F766E", "stroke_width": 1.5, "rx": 14, "title_color": "#FFFFFF"},
            "env_box": {"fill": "#FFFFFF", "stroke": "#CBD5E1", "stroke_width": 1.5, "rx": 14, "title_color": "#0F172A"},
        },
        "nodes": {
            "portal": {"fill": "#1E3A8A", "stroke": "#1E3A8A", "text": "#FFFFFF", "font_weight": "600", "rx": 8, "shadow": True},
            "standard": {"fill": "#EFF6FF", "stroke": "#BFDBFE", "text": "#1E3A8A", "font_weight": "500", "rx": 8, "shadow": False},
            "core_focus": {"fill": "url(#coreFocusGrad)", "stroke": "#1D4ED8", "ring": "#93C5FD", "text": "#FFFFFF", "font_weight": "700", "rx": 10, "shadow": True},
            "tech": {"fill": "#334155", "stroke": "#334155", "text": "#FFFFFF", "font_weight": "600", "rx": 8, "shadow": True},
            "external": {"fill": "#475569", "stroke": "#475569", "text": "#FFFFFF", "font_weight": "600", "rx": 8, "shadow": True},
            "object_tile": {"fill": "#F8FAFC", "stroke": "#E2E8F0", "text": "#1E293B", "font_weight": "600", "rx": 10, "shadow": False},
            "header_bar": {"fill": "#1D4ED8", "stroke": "#1D4ED8", "text": "#FFFFFF", "font_weight": "700", "rx": 8, "shadow": False},
            "side_label": {"fill": "#1E3A8A", "stroke": "#1E3A8A", "text": "#FFFFFF", "font_weight": "700", "rx": 10, "shadow": False},
            "sub_card": {"fill": "#FFFFFF", "stroke": "#CBD5E1", "text": "#1E293B", "font_weight": "600", "rx": 8, "shadow": False},
            "teal_header": {"fill": "#0F766E", "stroke": "#0F766E", "text": "#FFFFFF", "font_weight": "700", "rx": 8, "shadow": False},
            "teal_card": {"fill": "#FFFFFF", "stroke": "#99F6E4", "text": "#115E59", "font_weight": "600", "rx": 8, "shadow": False},
            "channel_item": {"fill": "#F0FDFA", "stroke": "#5EEAD4", "text": "#115E59", "font_weight": "700", "rx": 8, "shadow": False},
            "indigo_card": {"fill": "#FFFFFF", "stroke": "#C7D2FE", "text": "#312E81", "font_weight": "600", "rx": 8, "shadow": False},
            "foundation_bar": {"fill": "#1E40AF", "stroke": "#1E40AF", "text": "#FFFFFF", "font_weight": "600", "rx": 7, "shadow": False},
            "system_primary": {"fill": "#1D4ED8", "stroke": "#1D4ED8", "text": "#FFFFFF", "font_weight": "700", "rx": 12, "shadow": True},
            "system_cmdb": {"fill": "#0F766E", "stroke": "#0F766E", "text": "#FFFFFF", "font_weight": "700", "rx": 12, "shadow": True},
            "system_itsm": {"fill": "#475569", "stroke": "#475569", "text": "#FFFFFF", "font_weight": "700", "rx": 12, "shadow": True},
            "vm_tile": {"fill": "#F8FAFC", "stroke": "#E2E8F0", "text": "#1E293B", "font_weight": "600", "rx": 10, "shadow": False},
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
    if icon_name == "server":
        return (
            f'<g transform="translate({cx - 16:.1f},{cy - 16:.1f})" fill="none" stroke="{color}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
            '<rect x="3" y="3" width="26" height="8" rx="2" fill="#EFF6FF"/>'
            '<rect x="3" y="13" width="26" height="8" rx="2" fill="#EFF6FF"/>'
            '<rect x="3" y="23" width="26" height="6" rx="2" fill="#EFF6FF"/>'
            f'<circle cx="7.5" cy="7" r="1.2" fill="{color}" stroke="none"/>'
            f'<circle cx="7.5" cy="17" r="1.2" fill="{color}" stroke="none"/>'
            '<line x1="13" y1="7" x2="24" y2="7"/>'
            '<line x1="13" y1="17" x2="24" y2="17"/>'
            '</g>'
        )
    if icon_name == "user_check":
        return (
            f'<g transform="translate({cx - 13:.1f},{cy - 13:.1f})" fill="none" stroke="{color}" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round">'
            '<circle cx="11" cy="8" r="4"/>'
            '<path d="M3.5,21 C3.5,16.8 6.8,14.5 11,14.5 C15.2,14.5 18.5,16.8 18.5,21"/>'
            '<polyline points="17.5,12 19.8,14.2 24,9.8"/>'
            '</g>'
        )
    if icon_name == "wrench":
        return (
            f'<g transform="translate({cx - 13:.1f},{cy - 13:.1f})" fill="none" stroke="{color}" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round">'
            '<path d="M18.5,4.5 C16.2,4.5 14.3,6.4 14.3,8.7 C14.3,9.3 14.4,9.8 14.6,10.3 L5.2,19.7 C4.4,20.5 4.4,21.8 5.2,22.6 C6,23.4 7.3,23.4 8.1,22.6 L17.5,13.2 C18,13.4 18.5,13.5 19.1,13.5 C21.4,13.5 23.3,11.6 23.3,9.3 C23.3,8.5 23.1,7.8 22.7,7.2 L20.1,9.8 L17.9,7.6 L20.5,5 C19.9,4.7 19.2,4.5 18.5,4.5 Z"/>'
            '</g>'
        )
    if icon_name == "subflow":
        return (
            f'<g transform="translate({cx - 14:.1f},{cy - 13:.1f})" fill="none" stroke="{color}" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">'
            '<rect x="2" y="9" width="7" height="6" rx="1.5" fill="#EFF6FF"/>'
            '<rect x="17" y="3" width="8" height="6" rx="1.5" fill="#EFF6FF"/>'
            '<rect x="17" y="15" width="8" height="6" rx="1.5" fill="#EFF6FF"/>'
            '<path d="M9,12 H13 V6 H17 M13,12 V18 H17"/>'
            '</g>'
        )
    if icon_name == "equipment":
        return (
            f'<g transform="translate({x:.1f},{y:.1f})" fill="none" stroke="{color}" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">'
            '<rect x="2.5" y="4" width="21" height="14" rx="2.5" fill="#EFF6FF"/>'
            '<rect x="6" y="7" width="9" height="6" rx="1" fill="#FFFFFF"/>'
            f'<circle cx="19" cy="9" r="1.2" fill="{color}" stroke="none"/>'
            f'<circle cx="19" cy="12.5" r="1.2" fill="{color}" stroke="none"/>'
            '<line x1="7" y1="21.5" x2="19" y2="21.5"/>'
            '<line x1="13" y1="18" x2="13" y2="21.5"/>'
            '</g>'
        )
    if icon_name == "storage_box":
        return (
            f'<g transform="translate({x:.1f},{y:.1f})" fill="none" stroke="{color}" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">'
            '<polygon points="13,3 23,8 23,18 13,23 3,18 3,8" fill="#EFF6FF"/>'
            '<polyline points="3,8 13,13 23,8"/>'
            '<line x1="13" y1="13" x2="13" y2="23"/>'
            '</g>'
        )
    if icon_name == "ring":
        return (
            f'<g transform="translate({x:.1f},{y:.1f})" fill="none" stroke="{color}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
            '<circle cx="13" cy="13" r="9" fill="#EFF6FF"/>'
            '<circle cx="13" cy="13" r="4" fill="#FFFFFF"/>'
            '</g>'
        )
    if icon_name == "double_ring":
        return (
            f'<g transform="translate({x:.1f},{y:.1f})" fill="none" stroke="{color}" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">'
            '<circle cx="9.5" cy="13" r="6.5" fill="#EFF6FF"/>'
            '<circle cx="9.5" cy="13" r="2.2" fill="#FFFFFF"/>'
            '<circle cx="16.5" cy="13" r="6.5" fill="#EFF6FF"/>'
            '<circle cx="16.5" cy="13" r="2.2" fill="#FFFFFF"/>'
            '</g>'
        )
    if icon_name == "grid_tray":
        return (
            f'<g transform="translate({x:.1f},{y:.1f})" fill="none" stroke="{color}" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round">'
            '<rect x="3" y="4" width="20" height="18" rx="2" fill="#EFF6FF"/>'
            '<line x1="9.6" y1="4" x2="9.6" y2="22"/>'
            '<line x1="16.3" y1="4" x2="16.3" y2="22"/>'
            '<line x1="3" y1="10" x2="23" y2="10"/>'
            '<line x1="3" y1="16" x2="23" y2="16"/>'
            '</g>'
        )
    if icon_name == "chip_array":
        return (
            f'<g transform="translate({x:.1f},{y:.1f})" fill="none" stroke="{color}" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round">'
            '<rect x="4" y="4" width="18" height="18" rx="2" fill="#EFF6FF"/>'
            '<rect x="8" y="8" width="4" height="4" rx="0.6" fill="#FFFFFF"/>'
            '<rect x="14" y="8" width="4" height="4" rx="0.6" fill="#FFFFFF"/>'
            '<rect x="8" y="14" width="4" height="4" rx="0.6" fill="#FFFFFF"/>'
            '<rect x="14" y="14" width="4" height="4" rx="0.6" fill="#FFFFFF"/>'
            '</g>'
        )
    if icon_name == "alert_badge":
        return (
            f'<g transform="translate({x:.1f},{y:.1f})" fill="none" stroke="{color}" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round">'
            '<polygon points="13,3 23,21 3,21" fill="#FEF3C7" stroke="#D97706"/>'
            '<line x1="13" y1="9.5" x2="13" y2="14.5" stroke="#B45309"/>'
            '<circle cx="13" cy="17.8" r="0.9" fill="#B45309" stroke="none"/>'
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

    if style.get("top_band_color"):
        bh = style.get("top_band_height", 44)
        bc = style["top_band_color"]
        parts.append(
            f'<path d="M {x} {y + rx} Q {x} {y} {x + rx} {y} L {x + w - rx} {y} Q {x + w} {y} {x + w} {y + rx} '
            f'L {x + w} {y + bh} L {x} {y + bh} Z" fill="{bc}"/>'
        )

    if style.get("left_band_color"):
        bw = style.get("left_band_width", 32)
        bc = style["left_band_color"]
        parts.append(
            f'<path d="M {x + rx} {y} Q {x} {y} {x} {y + rx} L {x} {y + h - rx} Q {x} {y + h} {x + rx} {y + h} '
            f'L {x + bw} {y + h} L {x + bw} {y} Z" fill="{bc}"/>'
        )
        lb_text = style.get("left_band_label", "")
        if lb_text:
            lb_fg = style.get("left_band_text_color", "#FFFFFF")
            lb_fs = style.get("left_band_font_size", 13)
            cx_lb = x + bw / 2
            cy_lb = y + h / 2
            parts.append(
                f'<text x="{cx_lb:.1f}" y="{cy_lb:.1f}" text-anchor="middle" dominant-baseline="central" '
                f'transform="rotate(-90 {cx_lb:.1f} {cy_lb:.1f})" font-family="{FONT_FAMILY}" '
                f'font-size="{lb_fs}" font-weight="700" fill="{lb_fg}">{esc(lb_text)}</text>'
            )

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
    shadow_attr = ' filter="url(#cardShadow)"' if style.get("shadow", cfg.get("shadow")) else ""

    parts: list[str] = []

    if cfg.get("ring"):
        parts.append(
            f'<rect x="{x - 4}" y="{y - 4}" width="{w + 8}" height="{h + 8}" rx="{rx + 3}" '
            f'fill="none" stroke="{cfg["ring"]}" stroke-width="2.5" opacity="0.9"/>'
        )

    shape_kind = style.get("shape", "rect")
    if shape_kind == "diamond":
        mx, my = x + w / 2, y + h / 2
        pts = f"{mx:.1f},{y:.1f} {x + w:.1f},{my:.1f} {mx:.1f},{y + h:.1f} {x:.1f},{my:.1f}"
        parts.append(
            f'<polygon points="{pts}" fill="{fill}" stroke="{stroke}" stroke-width="1.4"{shadow_attr}/>'
        )
    elif shape_kind == "circle":
        mx, my = x + w / 2, y + h / 2
        r = min(w, h) / 2
        parts.append(
            f'<circle cx="{mx:.1f}" cy="{my:.1f}" r="{r:.1f}" fill="{fill}" stroke="{stroke}" stroke-width="1.4"{shadow_attr}/>'
        )
    elif shape_kind == "cylinder":
        ry = max(5.0, min(11.0, h * 0.16))
        cx = x + w / 2
        parts.append(
            f'<path d="M {x:.1f} {y + ry:.1f} L {x:.1f} {y + h - ry:.1f} '
            f'A {w / 2:.1f} {ry:.1f} 0 0 0 {x + w:.1f} {y + h - ry:.1f} '
            f'L {x + w:.1f} {y + ry:.1f} Z" fill="{fill}" stroke="{stroke}" stroke-width="1.4"{shadow_attr}/>'
        )
        parts.append(
            f'<ellipse cx="{cx:.1f}" cy="{y + ry:.1f}" rx="{w / 2:.1f}" ry="{ry:.1f}" fill="{fill}" stroke="{stroke}" stroke-width="1.4"/>'
        )
    elif shape_kind == "image_card":
        cap = style.get("caption", el.get("label", ""))
        cap_h = 26 if cap else 0
        img_href = style.get("image_href", "")
        dark_cap = bool(style.get("dark_caption", False))
        cap_bg = "#1E293B" if dark_cap else "#F1F5F9"
        cap_fg = "#FFFFFF" if dark_cap else "#334155"
        pad = 6
        parts.append(
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="#FFFFFF" '
            f'stroke="{stroke}" stroke-width="1.3"{shadow_attr}/>'
        )
        if img_href:
            iw = max(1, w - pad * 2)
            ih = max(1, h - cap_h - pad * 2)
            parts.append(
                f'<image x="{x + pad}" y="{y + pad}" width="{iw}" height="{ih}" '
                f'href="{esc(img_href)}" preserveAspectRatio="xMidYMid meet"/>'
            )
        if cap:
            cy_bar = y + h - cap_h
            parts.append(
                f'<rect x="{x + 1}" y="{cy_bar}" width="{w - 2}" height="{cap_h - 1}" rx="{max(0, rx - 2)}" fill="{cap_bg}"/>'
            )
            parts.append(
                f'<rect x="{x + 1}" y="{cy_bar}" width="{w - 2}" height="{cap_h * 0.45:.1f}" fill="{cap_bg}"/>'
            )
            parts.append(
                f'<text x="{x + w / 2}" y="{cy_bar + cap_h / 2}" text-anchor="middle" dominant-baseline="central" '
                f'font-family="{FONT_FAMILY}" font-size="{style.get("font_size", 11.5)}" font-weight="600" fill="{cap_fg}">{esc(cap)}</text>'
            )
        return "\n  ".join(parts)
    elif shape_kind == "pill":
        pill_rx = h / 2
        parts.append(
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{pill_rx:.1f}" fill="{fill}" '
            f'stroke="{stroke}" stroke-width="1.4"{shadow_attr}/>'
        )
    elif shape_kind == "callout_card":
        accent_map = {
            "blue": ("#F0F7FF", "#93C5FD", "#1E3A8A", "#1D4ED8", "#1E293B"),
            "teal": ("#F0FDFA", "#5EEAD4", "#115E59", "#0F766E", "#134E4A"),
            "amber": ("#FFFBEB", "#FCD34D", "#92400E", "#D97706", "#78350F"),
            "slate": ("#F8FAFC", "#CBD5E1", "#0F172A", "#475569", "#334155"),
        }
        a_bg, a_stroke, a_title, a_badge, a_body = accent_map.get(
            style.get("accent_theme", "blue"), accent_map["blue"]
        )
        c_fill = style.get("fill", a_bg)
        c_stroke = style.get("stroke", a_stroke)
        c_title_fg = style.get("title_color", a_title)
        c_body_fg = style.get("text_color", a_body)
        c_badge_bg = style.get("step_badge_color", a_badge)
        raw_lines = el.get("label", "").split("\n")
        title_txt = style.get("title", raw_lines[0] if raw_lines else "")
        body_lines = style.get("body_lines", raw_lines[1:] if len(raw_lines) > 1 else [])
        num = str(style.get("step_badge", style.get("num", ""))).strip()
        parts.append(
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{c_fill}" '
            f'stroke="{c_stroke}" stroke-width="1.5"{shadow_attr}/>'
        )
        if num:
            parts.append(f'<circle cx="{x + 22}" cy="{y + 24}" r="11" fill="{c_badge_bg}"/>')
            parts.append(
                f'<text x="{x + 22}" y="{y + 24}" text-anchor="middle" dominant-baseline="central" '
                f'font-family="{FONT_FAMILY}" font-size="11.5" font-weight="700" fill="#FFFFFF">{esc(num)}</text>'
            )
            tx = x + 41
        else:
            tx = x + 16
        parts.append(
            f'<text x="{tx}" y="{y + 24}" dominant-baseline="central" font-family="{FONT_FAMILY}" '
            f'font-size="{style.get("title_size", 13.5)}" font-weight="700" fill="{c_title_fg}">{esc(title_txt)}</text>'
        )
        body_fs = style.get("font_size", 12)
        step_y = body_fs * 1.72
        for idx, bline in enumerate(body_lines):
            parts.append(
                f'<text x="{x + 16}" y="{y + 49 + idx * step_y:.1f}" dominant-baseline="central" '
                f'font-family="{FONT_FAMILY}" font-size="{body_fs}" font-weight="500" fill="{c_body_fg}">{esc(bline)}</text>'
            )
        return "\n  ".join(parts)
    elif shape_kind == "legend_box":
        c_fill = style.get("fill", "#FFFFFF")
        c_stroke = style.get("stroke", "#CBD5E1")
        title_txt = el.get("label", "图例")
        items = style.get("items", [])
        direction = style.get("direction", "vertical")
        parts.append(
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{c_fill}" '
            f'stroke="{c_stroke}" stroke-width="1.3"/>'
        )
        parts.append(
            f'<text x="{x + 18}" y="{y + 22}" dominant-baseline="central" font-family="{FONT_FAMILY}" '
            f'font-size="{style.get("title_size", 12.5)}" font-weight="700" fill="#475569">{esc(title_txt)}</text>'
        )
        item_fs = style.get("font_size", 12)
        if direction == "horizontal" and items:
            col_w = (w - 36) / len(items)
            for idx, it in enumerate(items):
                ix = x + 18 + idx * col_w
                iy = y + 44
                parts.append(
                    f'<rect x="{ix:.1f}" y="{iy}" width="15" height="15" rx="4" '
                    f'fill="{it.get("fill", "#EFF6FF")}" stroke="{it.get("stroke", "#1D4ED8")}" stroke-width="1.5"/>'
                )
                parts.append(
                    f'<text x="{ix + 22:.1f}" y="{iy + 7.5:.1f}" dominant-baseline="central" font-family="{FONT_FAMILY}" '
                    f'font-size="{item_fs}" font-weight="500" fill="#1E293B">{esc(it.get("label", ""))}</text>'
                )
        else:
            for idx, it in enumerate(items):
                iy = y + 42 + idx * 24
                parts.append(
                    f'<rect x="{x + 18}" y="{iy}" width="15" height="15" rx="4" '
                    f'fill="{it.get("fill", "#EFF6FF")}" stroke="{it.get("stroke", "#1D4ED8")}" stroke-width="1.5"/>'
                )
                parts.append(
                    f'<text x="{x + 41}" y="{iy + 7.5:.1f}" dominant-baseline="central" font-family="{FONT_FAMILY}" '
                    f'font-size="{item_fs}" font-weight="500" fill="#1E293B">{esc(it.get("label", ""))}</text>'
                )
        return "\n  ".join(parts)
    else:
        parts.append(
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" '
            f'stroke="{stroke}" stroke-width="1.2"{shadow_attr}/>'
        )

    icon = style.get("icon")
    label = el.get("label", "")
    if icon:
        icon_color = style.get("icon_color", "#2563EB")
        parts.append(render_icon(icon, x + w / 2, y + h * 0.37, color=icon_color))
        lines = label.split("\n")
        if len(lines) == 1:
            parts.append(
                f'<text x="{x + w / 2}" y="{y + h * 0.78}" text-anchor="middle" dominant-baseline="central" '
                f'font-family="{FONT_FAMILY}" font-size="{font_size}" font-weight="{fw}" fill="{text_color}">{esc(label)}</text>'
            )
        else:
            line_h = font_size * 1.28
            start_y = y + h * 0.72 - (len(lines) - 1) * line_h / 2
            for idx, line in enumerate(lines):
                parts.append(
                    f'<text x="{x + w / 2}" y="{start_y + idx * line_h}" text-anchor="middle" dominant-baseline="central" '
                    f'font-family="{FONT_FAMILY}" font-size="{font_size}" font-weight="{fw}" fill="{text_color}">{esc(line)}</text>'
                )
    else:
        lines = label.split("\n")
        if len(lines) == 1:
            parts.append(
                f'<text x="{x + w / 2}" y="{y + h / 2}" text-anchor="middle" dominant-baseline="central" '
                f'font-family="{FONT_FAMILY}" font-size="{font_size}" font-weight="{fw}" fill="{text_color}">{esc(label)}</text>'
            )
        else:
            line_h = font_size * 1.38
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

    step_badge = style.get("step_badge")
    if step_badge is not None and str(step_badge).strip():
        sb_pos = style.get("step_badge_pos", "top_right")
        sb_color = style.get("step_badge_color", "#1D4ED8")
        if sb_pos == "top_left":
            scx, scy = x + 6, y + 2
        elif sb_pos == "top_center":
            scx, scy = x + w / 2, y
        else:
            scx, scy = x + w - 6, y + 2
        parts.append(
            f'<circle cx="{scx:.1f}" cy="{scy:.1f}" r="12" fill="{sb_color}" stroke="#FFFFFF" stroke-width="2"/>'
        )
        parts.append(
            f'<text x="{scx:.1f}" y="{scy:.1f}" text-anchor="middle" dominant-baseline="central" '
            f'font-family="{FONT_FAMILY}" font-size="12" font-weight="700" fill="#FFFFFF">{esc(str(step_badge))}</text>'
        )

    return "\n  ".join(parts)


def render_pill_label(
    label: str,
    cx: float,
    cy: float,
    width: float | None = None,
    font_size: int = 13,
    pill_fill: str = "#FFFFFF",
    pill_stroke: str = "#CBD5E1",
    pill_text_color: str = "#334155",
) -> str:
    lines = label.split("\n")
    max_chars = max(len(line) for line in lines)
    w = width if width is not None else max(96, max_chars * (font_size * 0.92) + 22)
    h = len(lines) * (font_size * 1.45) + 14
    x = cx - w / 2
    y = cy - h / 2
    parts = [
        f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="8" fill="{pill_fill}" stroke="{pill_stroke}" stroke-width="1.2"/>'
    ]
    line_h = font_size * 1.4
    start_y = cy - (len(lines) - 1) * line_h / 2
    for idx, line in enumerate(lines):
        parts.append(
            f'<text x="{cx:.1f}" y="{start_y + idx * line_h:.1f}" text-anchor="middle" dominant-baseline="central" '
            f'font-family="{FONT_FAMILY}" font-size="{font_size}" font-weight="600" fill="{pill_text_color}">{esc(line)}</text>'
        )
    return "\n  ".join(parts)


def render_connector(el: dict[str, Any], theme: dict[str, Any]) -> str:
    layout = el.get("layout", {})
    x, y, w, h = layout.get("x", 0), layout.get("y", 0), layout.get("width", 0), layout.get("height", 0)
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
    elif kind == "bracket":
        bx = x + w - 4
        arm = 16
        parts.append(
            f'<path d="M {bx} {y + 2} L {bx - arm} {y + 2} Q {bx - arm - 6} {y + 2} {bx - arm - 6} {y + 10} '
            f'L {bx - arm - 6} {y + h - 10} Q {bx - arm - 6} {y + h - 2} {bx - arm} {y + h - 2} L {bx} {y + h - 2}" '
            f'fill="none" stroke="{color}" stroke-width="3" stroke-linecap="round"/>'
        )
        if label:
            lines = label.split("\n")
            font_size = style.get("font_size", 18)
            line_h = font_size * 1.35
            start_y = y + h / 2 - (len(lines) - 1) * line_h / 2
            tx = x + (w - arm - 18) / 2
            for idx, line in enumerate(lines):
                parts.append(
                    f'<text x="{tx:.1f}" y="{start_y + idx * line_h:.1f}" text-anchor="middle" dominant-baseline="central" '
                    f'font-family="{FONT_FAMILY}" font-size="{font_size}" font-weight="700" fill="#0F172A">{esc(line)}</text>'
                )
    elif kind == "polyline":
        pts = style.get("points", [])
        if len(pts) >= 2:
            d = f"M {pts[0][0]} {pts[0][1]} " + " ".join(f"L {p[0]} {p[1]}" for p in pts[1:])
            m_start = ' marker-start="url(#arrowHead)"' if style.get("bidirectional") else ""
            m_end = "" if style.get("no_arrow") else ' marker-end="url(#arrowHead)"'
            dash_attr = ' stroke-dasharray="6 4"' if style.get("dashed") else ""
            sw = style.get("stroke_width", 2.2)
            parts.append(
                f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{sw}" stroke-linejoin="round" stroke-linecap="round"{dash_attr}{m_start}{m_end}/>'
            )
            if label:
                lp = style.get("label_pos")
                if lp:
                    lx, ly = lp[0], lp[1]
                else:
                    lx = (pts[0][0] + pts[-1][0]) / 2
                    ly = (pts[0][1] + pts[-1][1]) / 2
                parts.append(
                    render_pill_label(
                        label,
                        lx,
                        ly,
                        width=style.get("label_width"),
                        font_size=style.get("font_size", 13),
                        pill_fill=style.get("pill_fill", "#FFFFFF"),
                        pill_stroke=style.get("pill_stroke", "#CBD5E1"),
                        pill_text_color=style.get("pill_text_color", "#334155"),
                    )
                )
    elif kind == "span_bar":
        fill = style.get("fill", "#EFF6FF")
        stroke = style.get("stroke", "#93C5FD")
        tc = style.get("text_color", "#1E3A8A")
        rx = style.get("rx", min(8, h / 2))
        sw = style.get("stroke_width", 1.2)
        parts.append(
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>'
        )
        if label:
            fs = style.get("font_size", 12)
            parts.append(
                f'<text x="{x + w / 2}" y="{y + h / 2}" text-anchor="middle" dominant-baseline="central" '
                f'font-family="{FONT_FAMILY}" font-size="{fs}" font-weight="600" fill="{tc}">{esc(label)}</text>'
            )
    return "\n  ".join(parts)


def check_readability(ir: dict[str, Any], width: int) -> list[str]:
    """Emit non-blocking readability warnings for wide canvases with small explicit font sizes."""
    warnings: list[str] = []
    if width < 1500:
        return warnings
    for el in ir.get("elements", []):
        style = el.get("style", {})
        fs = style.get("font_size")
        if isinstance(fs, (int, float)) and fs < 11:
            lbl = (el.get("label") or el.get("id", "")).replace("\n", " ")[:24]
            warnings.append(
                f"[readability] 画布宽度 {width}px 上「{lbl}」字号为 {fs}px（< 11px），"
                "建议改用不定宽紧凑排版或拆分为总览+详图。"
            )
    return warnings


def _estimate_line_width(line: str, font_size: float) -> float:
    total = 0.0
    for ch in line:
        if ord(ch) > 127:
            total += font_size * 1.02
        elif ch.isupper():
            total += font_size * 0.64
        else:
            total += font_size * 0.54
    return total


def _segment_intersects_rect(
    x1: float, y1: float, x2: float, y2: float,
    rx1: float, ry1: float, rx2: float, ry2: float,
) -> bool:
    """Liang-Barsky line segment vs axis-aligned rectangle intersection."""
    dx = x2 - x1
    dy = y2 - y1
    p = (-dx, dx, -dy, dy)
    q = (x1 - rx1, rx2 - x1, y1 - ry1, ry2 - y1)
    u1, u2 = 0.0, 1.0
    for pi, qi in zip(p, q):
        if pi == 0:
            if qi < 0:
                return False
        else:
            t = qi / pi
            if pi < 0:
                if t > u2:
                    return False
                if t > u1:
                    u1 = t
            else:
                if t < u1:
                    return False
                if t < u2:
                    u2 = t
    return u1 <= u2


def lint_geometry(ir: dict[str, Any], width: int = 1600, height: int | None = None) -> list[str]:
    """Low-false-positive, non-blocking geometry linter for Diagram IR."""
    warnings: list[str] = []
    elements = ir.get("elements", [])
    if height is None:
        max_bottom = max(
            (e["layout"]["y"] + e["layout"].get("height", 0) for e in elements if "layout" in e),
            default=858,
        )
        height = int(max_bottom + 32)

    nodes: list[tuple[str, str, float, float, float, float, dict[str, Any]]] = []

    for el in elements:
        etype = el.get("type")
        layout = el.get("layout")
        style = el.get("style", {})
        eid = el.get("id", "unknown")
        lbl = (el.get("label") or eid).replace("\n", " ")[:22]

        if layout and etype in ("container", "node", "connector"):
            x = layout.get("x", 0)
            y = layout.get("y", 0)
            w = layout.get("width", 0)
            h = layout.get("height", 0)
            if w > 0 and h > 0:
                if x < -2 or y < -2 or x + w > width + 2 or y + h > height + 2:
                    warnings.append(
                        f"[lint:out_of_bounds] 元素「{lbl}」({eid}) 超出画布范围 ({width}x{height})。"
                    )

        if etype == "node" and layout:
            x, y, w, h = layout["x"], layout["y"], layout.get("width", 0), layout.get("height", 0)
            if w > 0 and h > 0:
                nodes.append((eid, lbl, x, y, x + w, y + h, style))
                shape_kind = style.get("shape", "rect")
                if shape_kind not in ("image_card", "legend_box", "callout_card", "diamond") and el.get("label"):
                    variant = style.get("variant", "standard")
                    fs = float(style.get("font_size", 15 if variant != "core_focus" else 16))
                    max_line_w = max(_estimate_line_width(ln, fs) for ln in el["label"].split("\n"))
                    if max_line_w > w - 4:
                        warnings.append(
                            f"[lint:text_overflow] 卡片「{lbl}」({eid}) 估算字宽 {max_line_w:.0f}px 超过卡片宽度 {w:.0f}px，可能溢出或挤压换行。"
                        )

    # Peer node overlap check (skip intentional containment or allow_overlap)
    for i in range(len(nodes)):
        id1, l1, ax1, ay1, ax2, ay2, s1 = nodes[i]
        if s1.get("allow_overlap"):
            continue
        for j in range(i + 1, len(nodes)):
            id2, l2, bx1, by1, bx2, by2, s2 = nodes[j]
            if s2.get("allow_overlap"):
                continue
            ox = min(ax2, bx2) - max(ax1, bx1)
            oy = min(ay2, by2) - max(ay1, by1)
            if ox > 6 and oy > 6:
                a_contains_b = ax1 <= bx1 + 2 and ay1 <= by1 + 2 and ax2 >= bx2 - 2 and ay2 >= by2 - 2
                b_contains_a = bx1 <= ax1 + 2 and by1 <= ay1 + 2 and bx2 >= ax2 - 2 and by2 >= ay2 - 2
                if not a_contains_b and not b_contains_a:
                    warnings.append(
                        f"[lint:node_overlap] 同级卡片「{l1}」({id1}) 与「{l2}」({id2}) 存在明显重叠（{ox:.0f}x{oy:.0f}px）。"
                    )

    # Polyline interior crossing unrelated node check
    for el in elements:
        if el.get("type") != "connector":
            continue
        style = el.get("style", {})
        if style.get("kind") != "polyline":
            continue
        pts = style.get("points", [])
        if len(pts) < 2:
            continue
        eid = el.get("id", "unknown")
        start_pt, end_pt = pts[0], pts[-1]
        for seg_idx in range(len(pts) - 1):
            x1, y1 = float(pts[seg_idx][0]), float(pts[seg_idx][1])
            x2, y2 = float(pts[seg_idx + 1][0]), float(pts[seg_idx + 1][1])
            for nid, nlbl, nx1, ny1, nx2, ny2, nstyle in nodes:
                if nstyle.get("allow_overlap"):
                    continue
                if (nx1 - 12 <= start_pt[0] <= nx2 + 12 and ny1 - 12 <= start_pt[1] <= ny2 + 12):
                    continue
                if (nx1 - 12 <= end_pt[0] <= nx2 + 12 and ny1 - 12 <= end_pt[1] <= ny2 + 12):
                    continue
                if nx2 - nx1 <= 10 or ny2 - ny1 <= 10:
                    continue
                if _segment_intersects_rect(x1, y1, x2, y2, nx1 + 4, ny1 + 4, nx2 - 4, ny2 - 4):
                    warnings.append(
                        f"[lint:connector_crosses_node] 连线 {eid} 中段穿过无关卡片「{nlbl}」({nid})，建议绕行。"
                    )
                    break

    return warnings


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


def render_svg(
    ir: dict[str, Any],
    width: int = 1600,
    height: int | None = None,
    theme_name: str = "enterprise_blue",
    show_title: bool = False,
) -> str:
    theme = THEMES[theme_name]
    elements = ir.get("elements", [])

    containers = [e for e in elements if e["type"] == "container"]
    connectors = [e for e in elements if e["type"] == "connector"]
    nodes = [e for e in elements if e["type"] == "node"]
    texts = [e for e in elements if e["type"] == "text"]

    def container_order(el: dict[str, Any]) -> int:
        return int(el.get("style", {}).get("z_index", 1 if el.get("style", {}).get("variant") == "sub_group" else 0))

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
    for el in nodes:
        svg_lines.append("  " + render_node(el, theme))
    for el in connectors:
        svg_lines.append("  " + render_connector(el, theme))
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
    for w_msg in check_readability(ir, args.width) + lint_geometry(ir, width=args.width, height=args.height):
        print(w_msg, file=sys.stderr)
    svg = render_svg(ir, width=args.width, height=args.height, show_title=args.show_title)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(svg, encoding="utf-8")
    print(f"Rendered {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
