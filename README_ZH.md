# diagram-agent

[English](README.md) | [中文说明](README_ZH.md)

**基于证据链的架构图理解与规范重绘 Agent。**

`diagram-agent` 面向真实工作场景：读取 PPT 中画得不规范的架构图/流程图/拓扑图（甚至纯截图），或直接读取文字需求，先基于可观察的证据做结构理解与“体检”，把原图中的错别字、重复项和模糊意图向用户确认清楚，再输出结构清晰、视觉专业、**后续便于由 AI 持续修改**的标准架构图。

## 核心理念

```text
忠实观察 -> 显式推断 -> 选择性确认 -> 确定性出图
```

我们不把画图当成“黑盒抽卡”，而是拆成可审计的四步：

1. **忠实观察**：提取 PPT 原生元素、排版位置、视觉强调、周边正文以及截图中的信息。
2. **自动体检**：主动发现错别字、重复节点、孤立箭头、局部高亮和静态截图等问题。
3. **先确认再修改**：凡是涉及原图纠错或意图判断不准的地方，先向用户确认，绝不擅自静默篡改。
4. **确定性出图**：先生成标准化的结构底稿（Diagram IR），再通过确定性画图程序渲染出高清矢量图，确保后续只需改底稿就能稳定迭代。

## 两大核心场景

1. **场景 1：旧图理解与规范重绘（当前 MVP 重点）**
   输入现有 PPT 中的各类架构图、流程图、拓扑图或静态截图，忠实理解原意并纠错后，输出可直接放回汇报材料的独立高清规范图。
2. **场景 2：文字/文档直接生图（下一阶段）**
   输入一段文字描述或设计文档，基于同一套标准底稿与画图引擎，直接生成风格统一、结构严谨的规范架构图。

## 已确认的产品原则

- **聚焦“图本身”**：专注把图理解并重画为独立高质量图片，页面上的其他文字仅作为理解上下文的证据，不做整页 PPT 美化。
- **图内默认不画页面标题**：PPT 页面标题保留在底稿元数据中作为背景信息，默认不渲染进画布，避免贴回 PPT 时出现双标题。
- **统一视觉积木**：不按教科书式图型硬分类，所有图统一抽象为通用视觉积木（节点卡片、分层/泳道容器、虚线分区、连线、视觉强调、图标与标注）。
- **面向 AI 可持续修改**：优先保证标准底稿清晰、可校验、可由 AI 精准局部修改，而不是依赖人工拖拽微调。

## 真实样本成果展示

以下 7 张图完整覆盖了 6 页真实企业级 PPT 测试样本，全部通过规范校验，并由 `renderers/svg_renderer.py` 确定性渲染生成：

| 样例名称 | 原图难点与处理亮点 | 标准底稿 | 效果预览 |
| --- | --- | --- | --- |
| **EasyOps 平台产品架构** | 多层矩阵、门户括号分组、文字错别字修正 | [easyops-platform-architecture.ir.json](examples/easyops-platform-architecture.ir.json) | ![平台产品架构](docs/assets/easyops-platform-architecture.svg) |
| **CMDB 功能架构** | 保留组内核心高亮（`应用管理`）、清理重复与错字 | [cmdb-functional-architecture.ir.json](examples/cmdb-functional-architecture.ir.json) | ![CMDB 功能架构](docs/assets/cmdb-functional-architecture.svg) |
| **CMDB 模型设计** | 纯静态截图（占页面 38% 面积）全量还原、核心模型高亮、杂乱连线分组收敛 | [cmdb-model-design.ir.json](examples/cmdb-model-design.ir.json) | ![CMDB 模型设计](docs/assets/cmdb-model-design.svg) |
| **超融合监控功能架构** | 四层功能矩阵、亮黄/荧光绿配色收敛、修正副标题折行与命名规范 | [hyperconverged-monitoring-architecture.ir.json](examples/hyperconverged-monitoring-architecture.ir.json) | ![超融合监控功能架构](docs/assets/hyperconverged-monitoring-architecture.svg) |
| **Agent 部署拓扑架构** | 从拥挤的“一页两图”拆分为独立网络拓扑图，清晰区分代理隔离区与直连区 | [agent-deployment-topology.ir.json](examples/agent-deployment-topology.ir.json) | ![Agent 部署拓扑](docs/assets/agent-deployment-topology.svg) |
| **自动化平台四层引擎架构** | 四层联动、判断菱形、并行分支与分组总线，修正拼写并移除多余孤立箭头 | [automation-engine-architecture.ir.json](examples/automation-engine-architecture.ir.json) | ![自动化引擎架构](docs/assets/automation-engine-architecture.svg) |
| **DevOps 持续集成/部署流程** | 清理重复节点与孤立图标、剥离右侧界面截图、保留双向流转 | [devops-cicd-flow.ir.json](examples/devops-cicd-flow.ir.json) | ![DevOps CI/CD 流程](docs/assets/devops-cicd-flow.svg) |

## 快速上手

### 1. 环境准备

```bash
python3 -m venv .venv
.venv/bin/pip install jsonschema python-pptx
```

### 2. 校验所有规范与样例底稿

```bash
.venv/bin/python tools/validate-fixtures.py
```

### 3. 提取 PPT 证据并自动体检

```bash
.venv/bin/python tools/extract_ppt_evidence.py 你的文件.pptx -o tmp/evidence.json
```

脚本会自动提取页面元素、位置关系、颜色高亮与嵌入式图片，并输出体检报告（错别字、重复文案、孤立图形、静态截图占比等）。

### 4. 将标准底稿渲染为高清矢量图

```bash
.venv/bin/python renderers/svg_renderer.py examples/cmdb-functional-architecture.ir.json -o dist/cmdb-functional-architecture.svg
```

如需在图内显示标题，可额外加上 `--show-title` 参数。

## 当前进度

- **V0.1 规范定义**：已完成核心概念、Agent 循环、置信度闸门与 7 份核心规范定义。
- **V0.2 可复用 Skill 与画图引擎（当前）**：
  - [x] PPT 自动证据提取与架构图体检器（`tools/extract_ppt_evidence.py`）
  - [x] 企业蓝灰配色体系与通用视觉积木画图引擎（`renderers/svg_renderer.py`）
  - [x] 完整跑通 6 页测试 PPT、产出 7 张企业级架构/流程图并通过验收（含纯截图还原与一页两图拆分）
  - [x] 将场景 1 全套工作流封装为标准可复用 Skill（[`skills/diagram-reconstruct/SKILL.md`](skills/diagram-reconstruct/SKILL.md)）
  - [ ] 封装场景 2 Skill（`diagram-generate`：文字/文档直接生图）

更多已确认的产品边界与视觉规范，请查看 [docs/product-decisions.md](docs/product-decisions.md)。
