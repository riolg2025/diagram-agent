#!/usr/bin/env python3
"""Extract V0.1 evidence records and run diagram health checks on a PowerPoint (.pptx) deck."""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path
from typing import Any

try:
    from pptx import Presentation
    from pptx.enum.shapes import MSO_SHAPE_TYPE
except ImportError:
    print("Missing dependency: python-pptx")
    print("Install it with: pip install python-pptx")
    sys.exit(2)


EMU_PER_INCH = 914400.0
COMMON_TYPOS = {
    "commad": "Command",
    "apigateway": "API Gateway",
    "exector": "Executor",
}


def emu_to_in(value: int | None) -> float:
    return round((value or 0) / EMU_PER_INCH, 3)


def get_fill_rgb(shape: Any) -> str | None:
    try:
        if shape.fill.type is not None and hasattr(shape.fill, "fore_color"):
            fc = shape.fill.fore_color
            if fc.type is not None and hasattr(fc, "rgb") and fc.rgb is not None:
                return f"#{fc.rgb}"
    except Exception:
        pass
    return None


def get_line_info(shape: Any) -> dict[str, Any]:
    info: dict[str, Any] = {}
    try:
        if shape.line.fill.type is not None and hasattr(shape.line.color, "rgb") and shape.line.color.rgb is not None:
            info["stroke"] = f"#{shape.line.color.rgb}"
        if shape.line.dash_style is not None:
            dash_name = str(shape.line.dash_style).split(".")[0].lower()
            if "dash" in str(shape.line.dash_style).lower():
                info["border_style"] = "dashed"
            else:
                info["border_style"] = dash_name
    except Exception:
        pass
    return info


def normalize_text(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def flatten_shapes(shapes: Any, offset_x: int = 0, offset_y: int = 0, group_path: str = "") -> list[dict[str, Any]]:
    """Recursively collect shapes with bounding boxes and visual attributes."""
    items: list[dict[str, Any]] = []
    for shape in shapes:
        stype = str(shape.shape_type).split(".")[-1]
        name = f"{group_path}/{shape.name}" if group_path else shape.name
        if shape.shape_type == MSO_SHAPE_TYPE.GROUP:
            items.extend(flatten_shapes(shape.shapes, offset_x=offset_x, offset_y=offset_y, group_path=name))
            continue

        left = emu_to_in(shape.left)
        top = emu_to_in(shape.top)
        width = emu_to_in(shape.width)
        height = emu_to_in(shape.height)
        area = round(width * height, 3)

        entry: dict[str, Any] = {
            "name": name,
            "shape_type": stype,
            "region": {"x": left, "y": top, "width": width, "height": height},
            "area": area,
            "fill": get_fill_rgb(shape),
            "line": get_line_info(shape),
            "in_group": bool(group_path),
            "text": "",
            "table_rows": None,
        }
        if shape.shape_type == MSO_SHAPE_TYPE.TABLE:
            rows: list[list[str]] = []
            for row in shape.table.rows:
                rows.append([normalize_text(cell.text) for cell in row.cells])
            entry["table_rows"] = rows
        elif shape.has_text_frame:
            entry["text"] = normalize_text(shape.text_frame.text)
        items.append(entry)
    return items


def analyze_slide(slide: Any, slide_num: int, slide_w: float, slide_h: float, filename: str) -> dict[str, Any]:
    slide_area = slide_w * slide_h
    raw_items = flatten_shapes(slide.shapes)
    raw_items.sort(key=lambda i: (i["region"]["y"], i["region"]["x"]))

    evidence: list[dict[str, Any]] = []
    checks: list[dict[str, Any]] = []
    seq = 0

    def next_id() -> str:
        nonlocal seq
        seq += 1
        return f"e-s{slide_num}-{seq:03d}"

    slide_title = ""
    large_pictures: list[dict[str, Any]] = []
    text_items: list[tuple[str, str, dict[str, Any]]] = []  # (evidence_id, text, item)
    peer_boxes: list[tuple[str, str, str | None, dict[str, Any]]] = []  # (eid, text, fill, item)

    for item in raw_items:
        stype = item["shape_type"]
        region = item["region"]
        text = item["text"]
        line_info = item["line"]

        # 1. Slide title (top banner) -> context evidence, not diagram body
        if not slide_title and text and region["y"] < 0.75 and region["width"] > 3.0:
            slide_title = text
            evidence.append({
                "id": next_id(),
                "type": "context",
                "source": "ppt_native",
                "content": {"role": "slide_title", "text": text},
                "confidence": 0.99,
                "artifact_ref": f"slide-{slide_num}/{item['name']}",
                "provenance": {"method": "python-pptx", "artifact": filename, "region": region},
            })
            continue

        # 2. Tables
        if item["table_rows"] is not None:
            eid = next_id()
            non_empty = [cell for row in item["table_rows"] for cell in row if cell]
            evidence.append({
                "id": eid,
                "type": "container",
                "source": "ppt_native",
                "content": {"kind": "table", "rows": item["table_rows"]},
                "confidence": 0.98,
                "artifact_ref": f"slide-{slide_num}/{item['name']}",
                "provenance": {"method": "python-pptx", "artifact": filename, "region": region},
            })
            for cell_text in non_empty:
                text_items.append((eid, cell_text, item))
            continue

        # 3. Pictures (distinguish small icons vs large screenshots)
        if "PICTURE" in stype:
            ratio = item["area"] / slide_area
            eid = next_id()
            kind = "large_screenshot" if ratio >= 0.08 else "icon_or_small_image"
            evidence.append({
                "id": eid,
                "type": "shape",
                "source": "ppt_native",
                "content": {"kind": kind, "area_ratio": round(ratio, 3)},
                "confidence": 0.99,
                "artifact_ref": f"slide-{slide_num}/{item['name']}",
                "provenance": {"method": "python-pptx", "artifact": filename, "region": region},
            })
            if ratio >= 0.08:
                large_pictures.append({"evidence_id": eid, "area_ratio": round(ratio, 3), "region": region})
            continue

        # 4. Lines & arrow connectors
        if "LINE" in stype or "箭头" in item["name"] or "arrow" in item["name"].lower():
            evidence.append({
                "id": next_id(),
                "type": "connector",
                "source": "ppt_native",
                "content": {"shape_name": item["name"], "text": text} if text else {"shape_name": item["name"]},
                "confidence": 0.95,
                "artifact_ref": f"slide-{slide_num}/{item['name']}",
                "provenance": {"method": "python-pptx", "artifact": filename, "region": region},
            })
            continue

        # 5. Dashed or large empty enclosing containers
        if not text and (line_info.get("border_style") == "dashed" or item["area"] >= 4.0):
            vg = {}
            if line_info.get("border_style"):
                vg["border_style"] = line_info["border_style"]
            if item["fill"]:
                vg["fill"] = item["fill"]
            ev: dict[str, Any] = {
                "id": next_id(),
                "type": "container",
                "source": "geometry_analysis",
                "content": {"shape_name": item["name"], "border_style": line_info.get("border_style", "solid")},
                "confidence": 0.92,
                "artifact_ref": f"slide-{slide_num}/{item['name']}",
                "provenance": {"method": "python-pptx", "artifact": filename, "region": region},
            }
            if vg:
                ev["visual_grammar"] = vg
            evidence.append(ev)
            continue

        # 6. Long side bullet notes -> page context
        if text and (len(text) > 55 or text.count("、") >= 3 or re.search(r"1[、.]\s*.*2[、.]", text)):
            evidence.append({
                "id": next_id(),
                "type": "context",
                "source": "ppt_native",
                "content": {"role": "explanatory_notes", "text": text},
                "confidence": 0.97,
                "artifact_ref": f"slide-{slide_num}/{item['name']}",
                "provenance": {"method": "python-pptx", "artifact": filename, "region": region},
            })
            continue

        # 7. Standard text / labeled node
        if text:
            eid = next_id()
            ev_node: dict[str, Any] = {
                "id": eid,
                "type": "text" if "TEXT_BOX" in stype else "shape",
                "source": "ppt_native",
                "content": text,
                "confidence": 0.99,
                "artifact_ref": f"slide-{slide_num}/{item['name']}",
                "provenance": {"method": "python-pptx", "artifact": filename, "region": region},
            }
            if item["fill"] or line_info:
                vg = {}
                if item["fill"]:
                    vg["fill"] = item["fill"]
                if line_info:
                    vg.update(line_info)
                ev_node["visual_grammar"] = vg
            evidence.append(ev_node)
            text_items.append((eid, text, item))
            if "AUTO_SHAPE" in stype and 0.25 <= item["area"] <= 1.2:
                peer_boxes.append((eid, text, item["fill"], item))

    # --- Automated Health Checks (Observable findings only, never silent fixes) ---

    # Check A: Screenshot dominance
    total_large_pic_ratio = sum(p["area_ratio"] for p in large_pictures)
    if total_large_pic_ratio >= 0.30 and len(text_items) <= 5:
        mode = "screenshot_dominant"
        checks.append({
            "kind": "screenshot_diagram",
            "severity": "high",
            "message": f"本页主图是静态截图（占页面面积 {total_large_pic_ratio:.0%}），需交给视觉识别通道并结合右侧文字上下文理解。",
            "evidence_ids": [p["evidence_id"] for p in large_pictures],
        })
    elif large_pictures:
        mode = "mixed"
        checks.append({
            "kind": "auxiliary_screenshots",
            "severity": "info",
            "message": f"本页包含 {len(large_pictures)} 张大尺寸配图/界面截图，重画架构图时通常无需把软件截图画进图内。",
            "evidence_ids": [p["evidence_id"] for p in large_pictures],
        })
    else:
        mode = "native"

    # Check B: Repeated Chinese characters/words (e.g. "管理管理")
    for eid, txt, _ in text_items:
        m = re.search(r"([\u4e00-\u9fff]{2,4})\1", txt)
        if m:
            checks.append({
                "kind": "repeated_word",
                "severity": "warn",
                "message": f"疑似多字/叠词：「{txt}」（重复出现「{m.group(1)}」），建议向用户确认是否修正。",
                "evidence_ids": [eid],
            })

    # Check C: Common English typos or missing space
    for eid, txt, _ in text_items:
        low = txt.lower()
        for wrong, suggestion in COMMON_TYPOS.items():
            if wrong in low:
                checks.append({
                    "kind": "possible_typo",
                    "severity": "warn",
                    "message": f"疑似拼写或格式不规范：「{txt}」（建议确认是否改为「{suggestion}」）。",
                    "evidence_ids": [eid],
                })

    # Check D: Duplicate or near-duplicate labels (e.g. "交换机" vs "交换机管理", or repeated step target)
    short_labels = [(eid, txt) for eid, txt in [(e, t) for e, t, _ in text_items] if 2 <= len(txt) <= 12]
    base_map: dict[str, list[tuple[str, str]]] = {}
    for eid, txt in short_labels:
        base = re.sub(r"管理$", "", txt)
        if len(base) >= 2:
            base_map.setdefault(base, []).append((eid, txt))
    for base, entries in base_map.items():
        distinct_texts = {t for _, t in entries}
        if len(entries) >= 2 and len(distinct_texts) >= 2 and base not in {"业务", "应用", "数据库", "中间件"}:
            checks.append({
                "kind": "near_duplicate_label",
                "severity": "warn",
                "message": f"同页出现疑似重复或命名不统一项：{' / '.join(sorted(distinct_texts))}，建议确认是否合并或统一命名。",
                "evidence_ids": [e for e, _ in entries],
            })

    # Check E: Repeated deployment/step phrase (e.g. "部署到开发环境" appearing twice)
    step_targets: dict[str, list[tuple[str, str]]] = {}
    for eid, txt, _ in text_items:
        m = re.search(r"部署到([\u4e00-\u9fffA-Za-z]+环境)", txt)
        if m:
            step_targets.setdefault(m.group(1), []).append((eid, txt))
    for target, entries in step_targets.items():
        if len(entries) >= 2:
            checks.append({
                "kind": "duplicate_step_target",
                "severity": "warn",
                "message": f"多个步骤同时写着「部署到{target}」（{'；'.join(t for _, t in entries)}），疑似写错环境名，需确认。",
                "evidence_ids": [e for e, _ in entries],
            })

    # Check F: Visual highlight anomaly among similarly-sized peer nodes (whole slide + inside enclosing containers)
    flagged_highlights: set[str] = set()
    containers = [
        i for i in raw_items
        if not i["text"] and (i["line"].get("border_style") == "dashed" or i["area"] >= 4.0)
    ]
    for box in containers:
        bx, by = box["region"]["x"], box["region"]["y"]
        bw, bh = box["region"]["width"], box["region"]["height"]
        inside = [
            (eid, txt, fill, item) for eid, txt, fill, item in peer_boxes
            if bx <= item["region"]["x"] and item["region"]["x"] + item["region"]["width"] <= bx + bw + 0.1
            and by <= item["region"]["y"] and item["region"]["y"] + item["region"]["height"] <= by + bh + 0.1
        ]
        if len(inside) >= 4:
            local_counts = Counter(fill for _, _, fill, _ in inside)
            for eid, txt, fill, _ in inside:
                if fill is not None and local_counts[fill] == 1 and eid not in flagged_highlights:
                    flagged_highlights.add(eid)
                    checks.append({
                        "kind": "highlight_intent_ambiguous",
                        "severity": "warn",
                        "message": f"同一分组内「{txt}」单独使用了高亮色（{fill}），与同组其他卡片不同，建议向用户确认是否代表核心重点。",
                        "evidence_ids": [eid],
                    })
    if len(peer_boxes) >= 6:
        fill_counts = Counter(fill for _, _, fill, _ in peer_boxes)
        for eid, txt, fill, _ in peer_boxes:
            if fill is not None and fill_counts[fill] == 1 and eid not in flagged_highlights:
                flagged_highlights.add(eid)
                checks.append({
                    "kind": "highlight_intent_ambiguous",
                    "severity": "warn",
                    "message": f"「{txt}」使用了独立高亮色（{fill}），与其他同类卡片不同，建议向用户确认是否代表核心重点。",
                    "evidence_ids": [eid],
                })

    # Check G: Ungrouped freeform icons near bottom edge (like displaced server icon on Slide 6)
    freeforms = [i for i in raw_items if "FREEFORM" in i["shape_type"] and not i["in_group"] and i["area"] < 0.5]
    for ff in freeforms:
        if ff["region"]["y"] > slide_h - 0.8:
            checks.append({
                "kind": "orphan_icon",
                "severity": "warn",
                "message": f"页面底部边缘发现一个未编组的孤立图标（{ff['name']}，位于底部 y={ff['region']['y']}in），疑似拖拽错位。",
                "evidence_ids": [],
            })

    return {
        "slide_number": slide_num,
        "slide_title": slide_title,
        "mode": mode,
        "stats": {
            "evidence_count": len(evidence),
            "text_count": len(text_items),
            "large_screenshots": len(large_pictures),
            "health_warnings": sum(1 for c in checks if c["severity"] in ("warn", "high")),
        },
        "health_checks": checks,
        "evidence": evidence,
    }


def print_summary(report: dict[str, Any]) -> None:
    print(f"=== PPT 自动读取与体检报告：{report['source_file']}（共 {report['slide_count']} 页）===")
    for s in report["slides"]:
        mode_label = {
            "native": "原生可编辑图形",
            "mixed": "原生图形 + 辅助截图",
            "screenshot_dominant": "纯截图主图（需视觉识别）",
        }[s["mode"]]
        st = s["stats"]
        print(f"\n[第 {s['slide_number']} 页] {s['slide_title'] or '（无页标题）'}")
        print(f"  构成：{mode_label} | 提取证据 {st['evidence_count']} 条 | 待确认问题 {st['health_warnings']} 项")
        if s["health_checks"]:
            for chk in s["health_checks"]:
                tag = {"high": "重点", "warn": "待确认", "info": "提示"}.get(chk["severity"], "提示")
                print(f"  - [{tag}] {chk['message']}")
        else:
            print("  - 未发现明显错漏，可直接进入结构整理与确认。")


def main() -> int:
    parser = argparse.ArgumentParser(description="Extract V0.1 evidence and run health checks on a PPTX file.")
    parser.add_argument("pptx_path", type=Path, help="Path to input .pptx file.")
    parser.add_argument("--slide", type=int, default=None, help="Optional 1-based slide number to inspect.")
    parser.add_argument("-o", "--output", type=Path, default=None, help="Optional path to save full JSON report.")
    args = parser.parse_args()

    prs = Presentation(str(args.pptx_path))
    slide_w = emu_to_in(prs.slide_width)
    slide_h = emu_to_in(prs.slide_height)

    slides_out = []
    for idx, slide in enumerate(prs.slides, 1):
        if args.slide is not None and idx != args.slide:
            continue
        slides_out.append(analyze_slide(slide, idx, slide_w, slide_h, args.pptx_path.name))

    report = {
        "source_file": args.pptx_path.name,
        "slide_count": len(prs.slides),
        "slide_size_in": {"width": slide_w, "height": slide_h},
        "slides": slides_out,
    }

    print_summary(report)

    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"\n已保存完整证据清单：{args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
