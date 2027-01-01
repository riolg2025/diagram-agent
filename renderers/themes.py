#!/usr/bin/env python3
"""Unified visual theme library and safe enterprise brand palette derivation.

Shared by both renderers/svg_renderer.py and renderers/pptx_renderer.py so
SVG and native editable PowerPoint outputs stay 100% visually consistent.
"""

from __future__ import annotations

import colorsys
import json
from pathlib import Path
from typing import Any


def _hex_to_rgb(hex_color: str) -> tuple[int, int, int]:
    c = hex_color.strip().lstrip("#")
    if len(c) == 3:
        c = "".join(ch * 2 for ch in c)
    if len(c) != 6:
        raise ValueError(f"Invalid hex color: {hex_color}")
    return int(c[0:2], 16), int(c[2:4], 16), int(c[4:6], 16)


def _rgb_to_hex(r: int, g: int, b: int) -> str:
    return f"#{max(0, min(255, r)):02X}{max(0, min(255, g)):02X}{max(0, min(255, b)):02X}"


def _hsl_to_hex(h: float, l: float, s: float) -> str:
    r, g, b = colorsys.hls_to_rgb(h % 1.0, max(0.0, min(1.0, l)), max(0.0, min(1.0, s)))
    return _rgb_to_hex(round(r * 255), round(g * 255), round(b * 255))


def _relative_luminance(hex_color: str) -> float:
    r, g, b = (v / 255.0 for v in _hex_to_rgb(hex_color))
    def lin(c: float) -> float:
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    return 0.2126 * lin(r) + 0.7152 * lin(g) + 0.0722 * lin(b)


def contrast_ratio(fg_hex: str, bg_hex: str) -> float:
    """Compute WCAG 2.1 contrast ratio between two hex colors."""
    l1 = _relative_luminance(fg_hex)
    l2 = _relative_luminance(bg_hex)
    hi, lo = max(l1, l2), min(l1, l2)
    return (hi + 0.05) / (lo + 0.05)


def _ensure_white_contrast(h: float, l: float, s: float, target: float = 4.6) -> str:
    """Darken lightness until white text (#FFFFFF) achieves target WCAG contrast."""
    cur_l = l
    for _ in range(30):
        cand = _hsl_to_hex(h, cur_l, s)
        if contrast_ratio("#FFFFFF", cand) >= target:
            return cand
        cur_l = max(0.14, cur_l - 0.02)
    return _hsl_to_hex(h, cur_l, s)


THEMES: dict[str, dict[str, Any]] = {
    "enterprise_blue": {
        "name": "enterprise_blue",
        "mode": "light",
        "canvas_bg": "#F8FAFC",
        "title_color": "#0F172A",
        "subtitle_color": "#64748B",
        "accent": "#2563EB",
        "core_grad_start": "#1D4ED8",
        "core_grad_end": "#2563EB",
        "arrow_color": "#334155",
        "arrow_head": "#1E40AF",
        "pill_fill": "#FFFFFF",
        "pill_stroke": "#CBD5E1",
        "pill_text": "#334155",
        "legend_fill": "#FFFFFF",
        "legend_stroke": "#CBD5E1",
        "legend_title": "#475569",
        "legend_text": "#1E293B",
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
    },
    "consult_minimal": {
        "name": "consult_minimal",
        "mode": "light",
        "canvas_bg": "#FAFAF9",
        "title_color": "#111827",
        "subtitle_color": "#6B7280",
        "accent": "#1E3A5F",
        "core_grad_start": "#111827",
        "core_grad_end": "#1E3A5F",
        "arrow_color": "#4B5563",
        "arrow_head": "#1F2937",
        "pill_fill": "#FFFFFF",
        "pill_stroke": "#D1D5DB",
        "pill_text": "#1F2937",
        "legend_fill": "#FFFFFF",
        "legend_stroke": "#D1D5DB",
        "legend_title": "#374151",
        "legend_text": "#111827",
        "containers": {
            "layer": {"fill": "#FFFFFF", "stroke": "#D1D5DB", "stroke_width": 1.4, "rx": 10, "title_color": "#111827"},
            "dashed_zone": {"fill": "#F3F4F6", "stroke": "#9CA3AF", "stroke_width": 1.5, "dash": "7 5", "rx": 10, "title_color": "#1F2937"},
            "sub_group": {"fill": "#FFFFFF", "stroke": "#E5E7EB", "stroke_width": 1.2, "rx": 8, "title_color": "#1F2937"},
            "sidebar": {"fill": "#F3F4F6", "stroke": "#D1D5DB", "stroke_width": 1.4, "rx": 10, "title_color": "#111827"},
            "tech_layer": {"fill": "#F3F4F6", "stroke": "#D1D5DB", "stroke_width": 1.4, "rx": 10, "title_color": "#111827"},
            "band_blue": {"fill": "#F1F5F9", "stroke": "#CBD5E1", "stroke_width": 1.4, "rx": 10, "title_color": "#1E3A5F"},
            "band_slate": {"fill": "#F9FAFB", "stroke": "#D1D5DB", "stroke_width": 1.4, "rx": 10, "title_color": "#111827"},
            "band_teal": {"fill": "#F0F9F8", "stroke": "#B8DDD8", "stroke_width": 1.4, "rx": 10, "title_color": "#134E4A"},
            "band_indigo": {"fill": "#F5F3FF", "stroke": "#DDD6FE", "stroke_width": 1.4, "rx": 10, "title_color": "#3730A3"},
            "channel_bar": {"fill": "#1E3A5F", "stroke": "#1E3A5F", "stroke_width": 1.4, "rx": 10, "title_color": "#FFFFFF"},
            "env_box": {"fill": "#FFFFFF", "stroke": "#D1D5DB", "stroke_width": 1.4, "rx": 10, "title_color": "#111827"},
        },
        "nodes": {
            "portal": {"fill": "#111827", "stroke": "#111827", "text": "#FFFFFF", "font_weight": "600", "rx": 6, "shadow": False},
            "standard": {"fill": "#F3F4F6", "stroke": "#D1D5DB", "text": "#111827", "font_weight": "500", "rx": 6, "shadow": False},
            "core_focus": {"fill": "url(#coreFocusGrad)", "stroke": "#1E3A5F", "ring": "#94A3B8", "text": "#FFFFFF", "font_weight": "700", "rx": 8, "shadow": True},
            "tech": {"fill": "#374151", "stroke": "#374151", "text": "#FFFFFF", "font_weight": "600", "rx": 6, "shadow": False},
            "external": {"fill": "#4B5563", "stroke": "#4B5563", "text": "#FFFFFF", "font_weight": "600", "rx": 6, "shadow": False},
            "object_tile": {"fill": "#FFFFFF", "stroke": "#D1D5DB", "text": "#111827", "font_weight": "600", "rx": 8, "shadow": False},
            "header_bar": {"fill": "#1E3A5F", "stroke": "#1E3A5F", "text": "#FFFFFF", "font_weight": "700", "rx": 6, "shadow": False},
            "side_label": {"fill": "#111827", "stroke": "#111827", "text": "#FFFFFF", "font_weight": "700", "rx": 8, "shadow": False},
            "sub_card": {"fill": "#FFFFFF", "stroke": "#D1D5DB", "text": "#1F2937", "font_weight": "600", "rx": 6, "shadow": False},
            "teal_header": {"fill": "#134E4A", "stroke": "#134E4A", "text": "#FFFFFF", "font_weight": "700", "rx": 6, "shadow": False},
            "teal_card": {"fill": "#FFFFFF", "stroke": "#99D5CD", "text": "#134E4A", "font_weight": "600", "rx": 6, "shadow": False},
            "channel_item": {"fill": "#F1F5F9", "stroke": "#94A3B8", "text": "#1E3A5F", "font_weight": "700", "rx": 6, "shadow": False},
            "indigo_card": {"fill": "#FFFFFF", "stroke": "#C7D2FE", "text": "#312E81", "font_weight": "600", "rx": 6, "shadow": False},
            "foundation_bar": {"fill": "#1E3A5F", "stroke": "#1E3A5F", "text": "#FFFFFF", "font_weight": "600", "rx": 6, "shadow": False},
            "system_primary": {"fill": "#1E3A5F", "stroke": "#1E3A5F", "text": "#FFFFFF", "font_weight": "700", "rx": 10, "shadow": True},
            "system_cmdb": {"fill": "#134E4A", "stroke": "#134E4A", "text": "#FFFFFF", "font_weight": "700", "rx": 10, "shadow": True},
            "system_itsm": {"fill": "#4B5563", "stroke": "#4B5563", "text": "#FFFFFF", "font_weight": "700", "rx": 10, "shadow": True},
            "vm_tile": {"fill": "#F9FAFB", "stroke": "#D1D5DB", "text": "#111827", "font_weight": "600", "rx": 8, "shadow": False},
        },
    },
    "industrial_teal": {
        "name": "industrial_teal",
        "mode": "light",
        "canvas_bg": "#F4F7F6",
        "title_color": "#0F2A2E",
        "subtitle_color": "#4E686D",
        "accent": "#0F766E",
        "core_grad_start": "#0F4C5C",
        "core_grad_end": "#0F766E",
        "arrow_color": "#2E4E54",
        "arrow_head": "#0F4C5C",
        "pill_fill": "#FFFFFF",
        "pill_stroke": "#B8CECB",
        "pill_text": "#134E4A",
        "legend_fill": "#FFFFFF",
        "legend_stroke": "#B8CECB",
        "legend_title": "#2E4E54",
        "legend_text": "#0F2A2E",
        "containers": {
            "layer": {"fill": "#FFFFFF", "stroke": "#C2D4D1", "stroke_width": 1.5, "rx": 12, "title_color": "#0F2A2E"},
            "dashed_zone": {"fill": "#EDF7F5", "stroke": "#6BB8AD", "stroke_width": 1.6, "dash": "7 5", "rx": 12, "title_color": "#0F4C5C"},
            "sub_group": {"fill": "#FFFFFF", "stroke": "#C2D4D1", "stroke_width": 1.3, "rx": 10, "title_color": "#134E4A"},
            "sidebar": {"fill": "#E8F0EE", "stroke": "#B8CECB", "stroke_width": 1.5, "rx": 12, "title_color": "#0F2A2E"},
            "tech_layer": {"fill": "#E8F0EE", "stroke": "#B8CECB", "stroke_width": 1.5, "rx": 12, "title_color": "#0F2A2E"},
            "band_blue": {"fill": "#EDF5F7", "stroke": "#A9CBD4", "stroke_width": 1.5, "rx": 12, "title_color": "#0F4C5C"},
            "band_slate": {"fill": "#F4F7F6", "stroke": "#C2D4D1", "stroke_width": 1.5, "rx": 12, "title_color": "#0F2A2E"},
            "band_teal": {"fill": "#E9F7F4", "stroke": "#8AD1C5", "stroke_width": 1.5, "rx": 12, "title_color": "#115E59"},
            "band_indigo": {"fill": "#FEF7EC", "stroke": "#F2CF99", "stroke_width": 1.5, "rx": 12, "title_color": "#92400E"},
            "channel_bar": {"fill": "#0F4C5C", "stroke": "#0F4C5C", "stroke_width": 1.5, "rx": 12, "title_color": "#FFFFFF"},
            "env_box": {"fill": "#FFFFFF", "stroke": "#C2D4D1", "stroke_width": 1.5, "rx": 12, "title_color": "#0F2A2E"},
        },
        "nodes": {
            "portal": {"fill": "#0F4C5C", "stroke": "#0F4C5C", "text": "#FFFFFF", "font_weight": "600", "rx": 8, "shadow": True},
            "standard": {"fill": "#ECF7F5", "stroke": "#9AD5CB", "text": "#0F4C5C", "font_weight": "500", "rx": 8, "shadow": False},
            "core_focus": {"fill": "url(#coreFocusGrad)", "stroke": "#0F766E", "ring": "#5EEAD4", "text": "#FFFFFF", "font_weight": "700", "rx": 10, "shadow": True},
            "tech": {"fill": "#2E4E54", "stroke": "#2E4E54", "text": "#FFFFFF", "font_weight": "600", "rx": 8, "shadow": True},
            "external": {"fill": "#475569", "stroke": "#475569", "text": "#FFFFFF", "font_weight": "600", "rx": 8, "shadow": True},
            "object_tile": {"fill": "#F8FAFA", "stroke": "#D0DFDC", "text": "#0F2A2E", "font_weight": "600", "rx": 10, "shadow": False},
            "header_bar": {"fill": "#0F766E", "stroke": "#0F766E", "text": "#FFFFFF", "font_weight": "700", "rx": 8, "shadow": False},
            "side_label": {"fill": "#0F4C5C", "stroke": "#0F4C5C", "text": "#FFFFFF", "font_weight": "700", "rx": 10, "shadow": False},
            "sub_card": {"fill": "#FFFFFF", "stroke": "#C2D4D1", "text": "#0F2A2E", "font_weight": "600", "rx": 8, "shadow": False},
            "teal_header": {"fill": "#0F766E", "stroke": "#0F766E", "text": "#FFFFFF", "font_weight": "700", "rx": 8, "shadow": False},
            "teal_card": {"fill": "#FFFFFF", "stroke": "#8AD1C5", "text": "#0F4C5C", "font_weight": "600", "rx": 8, "shadow": False},
            "channel_item": {"fill": "#ECF7F5", "stroke": "#5EEAD4", "text": "#0F4C5C", "font_weight": "700", "rx": 8, "shadow": False},
            "indigo_card": {"fill": "#FFFFFF", "stroke": "#F2CF99", "text": "#92400E", "font_weight": "600", "rx": 8, "shadow": False},
            "foundation_bar": {"fill": "#0F4C5C", "stroke": "#0F4C5C", "text": "#FFFFFF", "font_weight": "600", "rx": 7, "shadow": False},
            "system_primary": {"fill": "#0F766E", "stroke": "#0F766E", "text": "#FFFFFF", "font_weight": "700", "rx": 12, "shadow": True},
            "system_cmdb": {"fill": "#0F4C5C", "stroke": "#0F4C5C", "text": "#FFFFFF", "font_weight": "700", "rx": 12, "shadow": True},
            "system_itsm": {"fill": "#475569", "stroke": "#475569", "text": "#FFFFFF", "font_weight": "700", "rx": 12, "shadow": True},
            "vm_tile": {"fill": "#F8FAFA", "stroke": "#D0DFDC", "text": "#0F2A2E", "font_weight": "600", "rx": 10, "shadow": False},
        },
    },
    "dark_exec": {
        "name": "dark_exec",
        "mode": "dark",
        "canvas_bg": "#0B1220",
        "title_color": "#F8FAFC",
        "subtitle_color": "#94A3B8",
        "accent": "#38BDF8",
        "core_grad_start": "#1D4ED8",
        "core_grad_end": "#0284C7",
        "arrow_color": "#94A3B8",
        "arrow_head": "#38BDF8",
        "pill_fill": "#1E293B",
        "pill_stroke": "#475569",
        "pill_text": "#E2E8F0",
        "legend_fill": "#111C30",
        "legend_stroke": "#334155",
        "legend_title": "#CBD5E1",
        "legend_text": "#E2E8F0",
        "containers": {
            "layer": {"fill": "#111C30", "stroke": "#293852", "stroke_width": 1.5, "rx": 14, "title_color": "#F1F5F9"},
            "dashed_zone": {"fill": "#13233D", "stroke": "#38BDF8", "stroke_width": 1.5, "dash": "7 5", "rx": 14, "title_color": "#BAE6FD"},
            "sub_group": {"fill": "#16233A", "stroke": "#334155", "stroke_width": 1.3, "rx": 10, "title_color": "#E2E8F0"},
            "sidebar": {"fill": "#142036", "stroke": "#334155", "stroke_width": 1.5, "rx": 14, "title_color": "#F1F5F9"},
            "tech_layer": {"fill": "#142036", "stroke": "#334155", "stroke_width": 1.5, "rx": 14, "title_color": "#F1F5F9"},
            "band_blue": {"fill": "#12243E", "stroke": "#2563EB", "stroke_width": 1.4, "rx": 12, "title_color": "#93C5FD"},
            "band_slate": {"fill": "#131F33", "stroke": "#334155", "stroke_width": 1.4, "rx": 12, "title_color": "#E2E8F0"},
            "band_teal": {"fill": "#0F292E", "stroke": "#14B8A6", "stroke_width": 1.4, "rx": 12, "title_color": "#5EEAD4"},
            "band_indigo": {"fill": "#1B1E3D", "stroke": "#6366F1", "stroke_width": 1.4, "rx": 12, "title_color": "#C7D2FE"},
            "channel_bar": {"fill": "#0F766E", "stroke": "#14B8A6", "stroke_width": 1.5, "rx": 14, "title_color": "#FFFFFF"},
            "env_box": {"fill": "#111C30", "stroke": "#334155", "stroke_width": 1.5, "rx": 14, "title_color": "#F1F5F9"},
        },
        "nodes": {
            "portal": {"fill": "#1D4ED8", "stroke": "#3B82F6", "text": "#FFFFFF", "font_weight": "600", "rx": 8, "shadow": True},
            "standard": {"fill": "#1B2B45", "stroke": "#3B5278", "text": "#E2E8F0", "font_weight": "500", "rx": 8, "shadow": False},
            "core_focus": {"fill": "url(#coreFocusGrad)", "stroke": "#38BDF8", "ring": "#38BDF8", "text": "#FFFFFF", "font_weight": "700", "rx": 10, "shadow": True},
            "tech": {"fill": "#1E293B", "stroke": "#475569", "text": "#F1F5F9", "font_weight": "600", "rx": 8, "shadow": True},
            "external": {"fill": "#334155", "stroke": "#64748B", "text": "#F8FAFC", "font_weight": "600", "rx": 8, "shadow": True},
            "object_tile": {"fill": "#1A2740", "stroke": "#334155", "text": "#E2E8F0", "font_weight": "600", "rx": 10, "shadow": False},
            "header_bar": {"fill": "#2563EB", "stroke": "#3B82F6", "text": "#FFFFFF", "font_weight": "700", "rx": 8, "shadow": False},
            "side_label": {"fill": "#1E40AF", "stroke": "#3B82F6", "text": "#FFFFFF", "font_weight": "700", "rx": 10, "shadow": False},
            "sub_card": {"fill": "#18263E", "stroke": "#334155", "text": "#E2E8F0", "font_weight": "600", "rx": 8, "shadow": False},
            "teal_header": {"fill": "#0F766E", "stroke": "#14B8A6", "text": "#FFFFFF", "font_weight": "700", "rx": 8, "shadow": False},
            "teal_card": {"fill": "#132D32", "stroke": "#14B8A6", "text": "#99F6E4", "font_weight": "600", "rx": 8, "shadow": False},
            "channel_item": {"fill": "#113337", "stroke": "#2DD4BF", "text": "#CCFBF1", "font_weight": "700", "rx": 8, "shadow": False},
            "indigo_card": {"fill": "#1E2246", "stroke": "#818CF8", "text": "#E0E7FF", "font_weight": "600", "rx": 8, "shadow": False},
            "foundation_bar": {"fill": "#1E40AF", "stroke": "#3B82F6", "text": "#FFFFFF", "font_weight": "600", "rx": 7, "shadow": False},
            "system_primary": {"fill": "#2563EB", "stroke": "#60A5FA", "text": "#FFFFFF", "font_weight": "700", "rx": 12, "shadow": True},
            "system_cmdb": {"fill": "#0F766E", "stroke": "#2DD4BF", "text": "#FFFFFF", "font_weight": "700", "rx": 12, "shadow": True},
            "system_itsm": {"fill": "#334155", "stroke": "#64748B", "text": "#F8FAFC", "font_weight": "700", "rx": 12, "shadow": True},
            "vm_tile": {"fill": "#1A2740", "stroke": "#334155", "text": "#E2E8F0", "font_weight": "600", "rx": 10, "shadow": False},
        },
    },
}


def derive_theme_from_hex(
    primary_hex: str,
    secondary_hex: str | None = None,
    name: str = "brand_custom",
) -> dict[str, Any]:
    """Derive a contrast-safe enterprise theme from 1–2 brand colors.

    Avoids raw eye-burning brand fills by clamping saturation and lightness into
    safe enterprise ranges while preserving the brand hue identity.
    """
    r, g, b = _hex_to_rgb(primary_hex)
    ph, pl, ps = colorsys.rgb_to_hls(r / 255.0, g / 255.0, b / 255.0)
    brand_s = max(0.35, min(0.76, ps if ps > 0.15 else 0.55))

    p_dark = _ensure_white_contrast(ph, min(0.30, max(0.22, pl)), min(0.72, brand_s), target=6.5)
    p_mid = _ensure_white_contrast(ph, min(0.42, max(0.30, pl)), min(0.78, brand_s), target=4.7)
    p_ring = _hsl_to_hex(ph, 0.72, min(0.68, brand_s))
    p_soft = _hsl_to_hex(ph, 0.96, min(0.45, brand_s * 0.65))
    p_zone = _hsl_to_hex(ph, 0.97, min(0.42, brand_s * 0.60))
    p_border = _hsl_to_hex(ph, 0.82, min(0.55, brand_s * 0.75))
    p_text_dark = _ensure_white_contrast(ph, 0.24, min(0.68, brand_s), target=7.5)

    if secondary_hex:
        sr, sg, sb = _hex_to_rgb(secondary_hex)
        sh, sl, ss = colorsys.rgb_to_hls(sr / 255.0, sg / 255.0, sb / 255.0)
        sec_s = max(0.32, min(0.70, ss if ss > 0.15 else 0.52))
    else:
        # Harmonious cool companion hue (teal if primary is warm/red/orange, slate-teal otherwise)
        sh = 0.48 if (ph < 0.18 or ph > 0.82) else ((ph + 0.38) % 1.0)
        sec_s = 0.58

    s_dark = _ensure_white_contrast(sh, 0.28, sec_s, target=5.5)
    s_soft = _hsl_to_hex(sh, 0.96, min(0.40, sec_s * 0.65))
    s_border = _hsl_to_hex(sh, 0.80, min(0.48, sec_s * 0.75))

    return {
        "name": name,
        "mode": "light",
        "brand_source": {"primary": primary_hex.upper(), "secondary": secondary_hex.upper() if secondary_hex else None},
        "canvas_bg": "#F8FAFC",
        "title_color": "#0F172A",
        "subtitle_color": "#64748B",
        "accent": p_mid,
        "core_grad_start": p_dark,
        "core_grad_end": p_mid,
        "arrow_color": "#334155",
        "arrow_head": p_dark,
        "pill_fill": "#FFFFFF",
        "pill_stroke": "#CBD5E1",
        "pill_text": "#334155",
        "legend_fill": "#FFFFFF",
        "legend_stroke": "#CBD5E1",
        "legend_title": "#475569",
        "legend_text": "#1E293B",
        "containers": {
            "layer": {"fill": "#FFFFFF", "stroke": "#CBD5E1", "stroke_width": 1.5, "rx": 14, "title_color": "#0F172A"},
            "dashed_zone": {"fill": p_zone, "stroke": p_border, "stroke_width": 1.6, "dash": "7 5", "rx": 14, "title_color": p_text_dark},
            "sub_group": {"fill": "#FFFFFF", "stroke": "#CBD5E1", "stroke_width": 1.3, "rx": 10, "title_color": "#1E293B"},
            "sidebar": {"fill": "#F1F5F9", "stroke": "#CBD5E1", "stroke_width": 1.5, "rx": 14, "title_color": "#0F172A"},
            "tech_layer": {"fill": "#F1F5F9", "stroke": "#CBD5E1", "stroke_width": 1.5, "rx": 14, "title_color": "#0F172A"},
            "band_blue": {"fill": p_zone, "stroke": p_border, "stroke_width": 1.5, "rx": 12, "title_color": p_text_dark},
            "band_slate": {"fill": "#F8FAFC", "stroke": "#CBD5E1", "stroke_width": 1.5, "rx": 12, "title_color": "#0F172A"},
            "band_teal": {"fill": s_soft, "stroke": s_border, "stroke_width": 1.5, "rx": 12, "title_color": s_dark},
            "band_indigo": {"fill": "#F5F3FF", "stroke": "#DDD6FE", "stroke_width": 1.5, "rx": 12, "title_color": "#3730A3"},
            "channel_bar": {"fill": s_dark, "stroke": s_dark, "stroke_width": 1.5, "rx": 14, "title_color": "#FFFFFF"},
            "env_box": {"fill": "#FFFFFF", "stroke": "#CBD5E1", "stroke_width": 1.5, "rx": 14, "title_color": "#0F172A"},
        },
        "nodes": {
            "portal": {"fill": p_dark, "stroke": p_dark, "text": "#FFFFFF", "font_weight": "600", "rx": 8, "shadow": True},
            "standard": {"fill": p_soft, "stroke": p_border, "text": p_text_dark, "font_weight": "500", "rx": 8, "shadow": False},
            "core_focus": {"fill": "url(#coreFocusGrad)", "stroke": p_mid, "ring": p_ring, "text": "#FFFFFF", "font_weight": "700", "rx": 10, "shadow": True},
            "tech": {"fill": "#334155", "stroke": "#334155", "text": "#FFFFFF", "font_weight": "600", "rx": 8, "shadow": True},
            "external": {"fill": "#475569", "stroke": "#475569", "text": "#FFFFFF", "font_weight": "600", "rx": 8, "shadow": True},
            "object_tile": {"fill": "#F8FAFC", "stroke": "#E2E8F0", "text": "#1E293B", "font_weight": "600", "rx": 10, "shadow": False},
            "header_bar": {"fill": p_mid, "stroke": p_mid, "text": "#FFFFFF", "font_weight": "700", "rx": 8, "shadow": False},
            "side_label": {"fill": p_dark, "stroke": p_dark, "text": "#FFFFFF", "font_weight": "700", "rx": 10, "shadow": False},
            "sub_card": {"fill": "#FFFFFF", "stroke": "#CBD5E1", "text": "#1E293B", "font_weight": "600", "rx": 8, "shadow": False},
            "teal_header": {"fill": s_dark, "stroke": s_dark, "text": "#FFFFFF", "font_weight": "700", "rx": 8, "shadow": False},
            "teal_card": {"fill": "#FFFFFF", "stroke": s_border, "text": s_dark, "font_weight": "600", "rx": 8, "shadow": False},
            "channel_item": {"fill": s_soft, "stroke": s_border, "text": s_dark, "font_weight": "700", "rx": 8, "shadow": False},
            "indigo_card": {"fill": "#FFFFFF", "stroke": "#C7D2FE", "text": "#312E81", "font_weight": "600", "rx": 8, "shadow": False},
            "foundation_bar": {"fill": p_dark, "stroke": p_dark, "text": "#FFFFFF", "font_weight": "600", "rx": 7, "shadow": False},
            "system_primary": {"fill": p_mid, "stroke": p_mid, "text": "#FFFFFF", "font_weight": "700", "rx": 12, "shadow": True},
            "system_cmdb": {"fill": s_dark, "stroke": s_dark, "text": "#FFFFFF", "font_weight": "700", "rx": 12, "shadow": True},
            "system_itsm": {"fill": "#475569", "stroke": "#475569", "text": "#FFFFFF", "font_weight": "700", "rx": 12, "shadow": True},
            "vm_tile": {"fill": "#F8FAFC", "stroke": "#E2E8F0", "text": "#1E293B", "font_weight": "600", "rx": 10, "shadow": False},
        },
    }


def extract_brand_colors_from_image(image_path: Path) -> tuple[str, str | None]:
    """Extract dominant primary (and optional secondary) brand colors from a Logo image.

    Automatically filters transparent, near-white, near-black, and low-saturation gray pixels.
    """
    from PIL import Image

    with Image.open(image_path) as im:
        rgba = im.convert("RGBA")
        rgba.thumbnail((140, 140))
        pixels = list(rgba.getdata())

    # 20 hue bins (18 degrees each)
    buckets: dict[int, list[tuple[int, int, int, float]]] = {}
    for r, g, b, a in pixels:
        if a < 128:
            continue
        h, l, s = colorsys.rgb_to_hls(r / 255.0, g / 255.0, b / 255.0)
        if l > 0.90 or l < 0.10 or s < 0.18:
            continue
        b_idx = int((h * 360.0) // 18) % 20
        weight = s * (1.0 - abs(l - 0.5))
        buckets.setdefault(b_idx, []).append((r, g, b, weight))

    if not buckets:
        return "#1E40AF", None

    ranked = sorted(buckets.items(), key=lambda kv: sum(p[3] for p in kv[1]), reverse=True)

    def bucket_avg_hex(items: list[tuple[int, int, int, float]]) -> str:
        tw = sum(p[3] for p in items) or 1.0
        ar = round(sum(p[0] * p[3] for p in items) / tw)
        ag = round(sum(p[1] * p[3] for p in items) / tw)
        ab = round(sum(p[2] * p[3] for p in items) / tw)
        return _rgb_to_hex(ar, ag, ab)

    primary_idx, primary_items = ranked[0]
    primary_hex = bucket_avg_hex(primary_items)
    primary_score = sum(p[3] for p in primary_items)

    secondary_hex: str | None = None
    for idx, items in ranked[1:]:
        dist = min(abs(idx - primary_idx), 20 - abs(idx - primary_idx))
        if dist >= 2 and sum(p[3] for p in items) >= primary_score * 0.18:
            secondary_hex = bucket_avg_hex(items)
            break

    return primary_hex, secondary_hex


def extract_brand_colors_from_pptx(pptx_path: Path) -> tuple[str, str | None]:
    """Extract dominant brand color from cover/header chrome of a finished PPTX deck."""
    from pptx import Presentation

    prs = Presentation(str(pptx_path))
    slide_h = float(prs.slide_height or 1)
    color_counts: dict[str, int] = {}

    for s_idx, slide in enumerate(prs.slides):
        for shp in slide.shapes:
            # Skip rotated shapes (likely watermarks)
            if abs(float(getattr(shp, "rotation", 0.0) or 0.0)) > 5.0:
                continue
            top_ratio = float(getattr(shp, "top", 0) or 0) / slide_h
            # Only inspect Slide 1 (cover) or top header zone (<= 20% height)
            if s_idx > 0 and top_ratio > 0.20:
                continue
            try:
                fill = shp.fill
                if fill and fill.type == 1 and fill.fore_color and fill.fore_color.rgb:
                    hx = f"#{fill.fore_color.rgb}"
                    r, g, b = _hex_to_rgb(hx)
                    _, l, s = colorsys.rgb_to_hls(r / 255.0, g / 255.0, b / 255.0)
                    if 0.10 <= l <= 0.88 and s >= 0.18:
                        color_counts[hx] = color_counts.get(hx, 0) + (2 if s_idx > 0 else 1)
            except Exception:
                continue

    if not color_counts:
        return "#1E40AF", None

    ranked = sorted(color_counts.items(), key=lambda kv: kv[1], reverse=True)
    primary = ranked[0][0]
    secondary = ranked[1][0] if len(ranked) > 1 else None
    return primary, secondary


def resolve_theme(
    theme_name: str = "enterprise_blue",
    theme_file: Path | None = None,
    brand_color: str | None = None,
    brand_logo: Path | None = None,
) -> dict[str, Any]:
    """Resolve final theme dict from file, brand logo, brand hex color, or preset name."""
    if theme_file is not None:
        return json.loads(theme_file.read_text(encoding="utf-8"))
    if brand_logo is not None:
        p_hex, s_hex = extract_brand_colors_from_image(brand_logo)
        return derive_theme_from_hex(p_hex, s_hex, name=f"brand_{brand_logo.stem}")
    if brand_color:
        parts = [p.strip() for p in brand_color.split(",") if p.strip()]
        p_hex = parts[0]
        s_hex = parts[1] if len(parts) > 1 else None
        return derive_theme_from_hex(p_hex, s_hex, name="brand_hex")
    if theme_name not in THEMES:
        valid = ", ".join(sorted(THEMES.keys()))
        raise ValueError(f"Unknown theme '{theme_name}'. Available presets: {valid}")
    return THEMES[theme_name]
