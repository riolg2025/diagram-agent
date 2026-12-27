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
- `"shape": "rect" | "diamond" | "circle"` (default `"rect"`).
- `"icon": "business" | "middleware" | "application" | "database" | "cloud" | "vmware" | "server" | "user_check" | "wrench" | "subflow"`.
- `"badge": "核心"` — pill badge on top-right corner.
- `"font_size": 14`, `"font_weight": "600"`. Use `\n` in `"label"` for multi-line text.

## 3. Connector Kinds (`type: "connector"`)

- `"kind": "polyline"` — orthogonal or multi-segment routed line using `"points": [[x1, y1], [x2, y2], ...]`.
  - Options: `"color"`, `"stroke_width"`, `"bidirectional": true/false`, `"dashed": true/false`, `"no_arrow": true/false`, `"label_pos": [x, y]`, `"label_width": 138`, `"font_size": 12`.
- `"kind": "bracket"` — left-facing grouping bracket with centered multi-line label.
- `"kind": "up_arrow"` — bold upward layer-to-layer arrow.
- `"kind": "bidirectional_pair"` — parallel two-way horizontal arrows with centered label.
- `"kind": "cycle"` — dual curved feedback loop with centered label.
