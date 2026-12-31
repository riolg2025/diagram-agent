# Visual Primitives Reference (`renderers/svg_renderer.py`)

Quick reference for authoring `schemas/diagram-ir.schema.json` compatible Diagram IR files using the Enterprise Blue-Slate theme.

## Element Types

Every entry in `"elements"` has `"id"`, `"type"` (`"container"`, `"node"`, `"connector"`, or `"text"`), optional `"label"`, `"layout"` (`x`, `y`, `width`, `height`), and `"style"`.

## 1. Container Variants (`type: "container"`)

| Variant | Visual Role | Typical Use |
| --- | --- | --- |
| `layer` | Clean white card with slate border | Horizontal architecture tiers |
| `band_blue` | Soft blue tint (`#F0F7FF`) | Highlighted platform / visualization layers |
| `band_slate` | Light slate tint (`#F8FAFC`) | Infrastructure / ingestion layers |
| `band_teal` | Soft teal tint (`#F0FDFA`) | Gateway / proxy / integration zones |
| `band_indigo` | Soft indigo tint (`#EEF2FF`) | Auxiliary or governance bands |
| `dashed_zone` | Blue-tinted dashed border | Engine internals, isolated network zones, logical groups |
| `sub_group` | Crisp inner white panel (`z_index: 1`) | Sub-modules inside a horizontal layer |
| `tech_layer` | Muted slate background (`#F1F5F9`) | Execution / runtime / technical foundation layer |
| `sidebar` | Vertical slate panel | Side governance / security pillars |
| `channel_bar` | Solid teal banner | Notification / channel bars |

Useful container style options:
- `"accent_bar": true`, `"accent_color": "#2563EB"` — vertical accent bar beside layer title.
- `"title_offset_y": 29`, `"title_size": 15`, `"title_align": "left" | "center"`, `"title_color": "#1E3A8A"`.
- `"top_band_color": "#1E3A8A"`, `"top_band_height": 44` — solid colored header strip.
- `"left_band_color": "#1E3A8A"`, `"left_band_width": 32`, `"left_band_label": "阶段名称"` — vertical left phase header strip for swimlanes.

## 2. Node Variants (`type: "node"`)

| Variant | Visual Role | Typical Use |
| --- | --- | --- |
| `standard` | Light blue card (`#EFF6FF`) | Standard functional modules |
| `core_focus` | Vibrant blue gradient + outer focus ring | User-confirmed core/highlighted modules (supports `"badge": "核心"`) |
| `header_bar` | Solid royal blue (`#1D4ED8`) | Primary views / dashboard tiles |
| `portal` | Deep navy (`#1E3A8A`) with shadow | Control centers, data pipelines, start/end circles |
| `teal_header` | Solid teal (`#0F766E`) | Proxy nodes, CMDB/integration hubs |
| `teal_card` | Crisp white card with teal border/text | Policy/management services, tool services |
| `indigo_card` | Crisp white card with indigo border/text | Secondary domain modules |
| `sub_card` | Neutral white card with slate border | Sub-steps, parallel branches |
| `tech` | Dark slate (`#334155`) | Executors (SSH, Ansible), IT infrastructure bar |
| `external` | Medium slate (`#475569`) | External systems (ITSM, third-party) |
| `object_tile` / `vm_tile` | Soft neutral tile (`#F8FAFC`) | Icon-topped tiles (hosts, subflows, objects) |

Useful node style options:
- `"shape": "rect" | "diamond" | "circle" | "pill" | "cylinder" | "image_card" | "callout_card" | "legend_box"` (default `"rect"`).
  - `"pill"` — full-rounded stadium pill (`rx = h / 2`) for start/end nodes or floating tags.
  - `"cylinder"` — vertical cylinder for warehouses, storage bins, or databases.
  - `"image_card"` — rounded frame for real product UI screenshots or reference graphics (`"image_href"`, optional `"caption"`, `"dark_caption": true/false`).
  - `"callout_card"` — structured annotation/keypoint card with circular numbered badge (`"step_badge"`), bold title (line 1 of `label`), and left-aligned body lines (`"body_lines"` or subsequent lines of `label`); supports `"accent_theme": "blue" | "teal" | "amber" | "slate"`.
  - `"legend_box"` — compact legend panel with title (`label`), `"items": [{"label": "...", "fill": "...", "stroke": "..."}]`, and `"direction": "vertical" | "horizontal"`.
- `"step_badge": "1"` — overlays a circular numbered badge on any node (`"step_badge_pos": "top_right" | "top_center" | "top_left"`, `"step_badge_color": "#1D4ED8"`).
- `"icon"`:
  - Software & IT: `"business" | "middleware" | "application" | "database" | "cloud" | "vmware" | "server" | "user_check" | "wrench" | "subflow"`.
  - Industrial & generic schematic: `"equipment" | "storage_box" | "ring" | "double_ring" | "grid_tray" | "chip_array" | "alert_badge"`.
- `"badge": "核心"` — pill badge on top-right corner.
- `"font_size": 14`, `"font_weight": "600"`. Use `\n` in `"label"` for multi-line text.

## 3. Connector Kinds (`type: "connector"`)

- `"kind": "polyline"` — orthogonal or multi-segment routed line using `"points": [[x1, y1], [x2, y2], ...]`.
  - Options: `"color"`, `"stroke_width"`, `"bidirectional": true/false`, `"dashed": true/false`, `"no_arrow": true/false`, `"label_pos": [x, y]`, `"label_width": 138`, `"font_size": 12`, `"pill_fill"`, `"pill_stroke"`, `"pill_text_color"`.
- `"kind": "span_bar"` — horizontal pill bar spanning columns in a matrix/timeline (uses `layout.x`, `y`, `width`, `height`, optional `"fill"`, `"stroke"`, `"text_color"`, `"font_size"`).
- `"kind": "bracket"` — left-facing grouping bracket with centered multi-line label.
- `"kind": "up_arrow"` — bold upward layer-to-layer arrow.
- `"kind": "bidirectional_pair"` — parallel two-way horizontal arrows with centered label.
- `"kind": "cycle"` — dual curved feedback loop with centered label.

## 4. Readability, Geometry Lint & PPT Evidence Checks

- `renderers/svg_renderer.py` and `tools/lint_diagram.py` emit non-blocking stderr warnings for:
  - Out-of-bounds elements (`out_of_bounds`), peer node overlaps (`node_overlap`), likely card text overflow (`text_overflow`), polyline interiors crossing unrelated cards (`connector_crosses_node`), and wide-canvas tiny fonts (`< 11px` when `width >= 1500`).
- `renderers/pptx_renderer.py` compiles the exact same Diagram IR JSON (single or multi-file) into a native editable 16:9 PowerPoint (`.pptx`) deck with editable containers, cards, connectors, badges, callout cards, legends, and embedded screenshots.
- `tools/extract_ppt_evidence.py` automatically:
  - Unpacks embedded Visio OLE objects (`.vsdx` ZIP inside `ppt/embeddings/*.bin`) to extract exact labels.
  - Reports dashed/faint connectors with start/end coordinates so none are silently dropped.
  - Flags embedded `.wmf`/`.emf` images (recommend high-DPI PDF render + crop) and reminds to preserve real product UI screenshots by default unless the user confirms replacing them.
