# diagram-agent

[English](README.md) | [中文说明](README_ZH.md)

**基于证据链的企业级架构图理解与编译引擎（统一 CLI + MCP 服务）。**

`diagram-agent` 专注解决企业技术方案与汇报材料里最难的一项工作：理解画得杂乱或不规范的架构图、流程图、拓扑图（含纯截图与嵌入式 Visio 对象），或直接从长篇文字方案出发，经由可审计的证据体检与人工确认后，确定性地输出**高清矢量图（SVG）**与**原生可编辑 16:9 PPT（`.pptx`）**。

既可以独立使用，也可以通过**统一命令行（`diagram-agent`）**或**零重依赖本地 MCP 服务（`diagram-agent-mcp`）**直接嵌入外部 AI-PPT 工具、Claude Code、Cursor、Codex、Gemini CLI 或 WorkBuddy。

## 产品定位：只把“架构图”做到极致

市面上的通用 AI-PPT 工具已经把封面、目录、文字排版做得足够好，但一碰到复杂的企业级架构图就普遍失真。因此 `diagram-agent` 坚持清晰的边界：

- **入口可以吃整份文档，输出只治架构图**：可以直接输入整份 `.pptx`、老版本 `.ppt`、`.pdf` 或截图集，系统自动忽略水印、自动跳过封面与纯文字页，把里面的架构图页挑出来批量重绘——省去手动逐页截图的麻烦。
- **不做通用 PPT 全文排版**：不接管封面、目录和正文文字页美化，避免与专业排版工具竞争。默认输出独立的矢量图和**纯架构图原生可编辑 PPT**，同时提供品牌色派生与可选安全区（Safe Area）适配接口，方便直接贴进公司模板或由外部 AI-PPT 工具拼装。

## 核心工作流

```text
多格式接入与分诊（.pptx / 老 .ppt / .pdf / 截图，自动忽略水印）
  -> 证据提取与自动体检（错别字、重复项、局部高亮、Visio/截图）
  -> 选择性人工确认（支持弹出式选择题，绝不静默篡改原意）
  -> 标准设计底稿 + 几何与可读性体检
  -> 确定性输出：高清矢量图（SVG）+ 原生可编辑 16:9 PPT（支持多主题与安全区）
```

## 核心能力

- **两大落地场景**：
  1. **旧图理解与规范重绘（`skills/diagram-reconstruct/`）**：读取现有 PPT/PDF/截图中的杂乱图表，核对错漏与业务意图后重绘为规范可编辑图表。
  2. **文字 / 白皮书直接生图（`skills/diagram-generate/`）**：从一段需求描述或长篇产品白皮书出发，规划并生成单张或成套架构图（1 张总览 + N 张专题详图）。
- **统一视觉积木体系**：所有图由同一套企业级积木拼装（节点卡片、数据库圆柱、胶囊标签、说明卡、图例框、步骤角标、带左侧竖向色带的泳道容器、真实产品截图卡、智能绕行连线、图标与标注）。
- **多主题皮肤与品牌安全取色**：内置 4 套企业主题（企业蓝 / 咨询极简 / 工业青灰 / 深色大屏），并支持从品牌 Logo、成品 PPT 页眉或主色值自动派生通过对比度校验的安全色板。
- **外部模板与安全区适配**：可选指定参考模板页（`--template`）或安全区坐标（`--safe-area`，支持 4:3 → 16:9 边缘锚点适配），方便外部 AI-PPT 工具把画好的架构图严丝合缝地嵌入页面。
- **对外标准接口**：提供统一 Python 接口、支持 `--json` 的命令行工具，以及零额外重依赖的本地 MCP 服务（开放 5 个核心工具与 3 项只读规范资源）。

## 真实样本成果展示

以下 11 张企业级架构/流程图均来自真实方案场景，全部通过规范校验，并由 `renderers/svg_renderer.py` 确定性渲染生成：

| 样例名称 | 原图难点与处理亮点 | 标准底稿 | 效果预览 |
| --- | --- | --- | --- |
| **EasyOps 平台产品架构** | 多层矩阵、门户括号分组、文字错别字修正 | [easyops-platform-architecture.ir.json](examples/easyops-platform-architecture.ir.json) | ![平台产品架构](docs/assets/easyops-platform-architecture.svg) |
| **CMDB 功能架构** | 保留组内核心高亮（`应用管理`）、清理重复与错字 | [cmdb-functional-architecture.ir.json](examples/cmdb-functional-architecture.ir.json) | ![CMDB 功能架构](docs/assets/cmdb-functional-architecture.svg) |
| **CMDB 模型设计** | 纯静态截图（占页面 38% 面积）全量还原、核心模型高亮、杂乱连线收敛 | [cmdb-model-design.ir.json](examples/cmdb-model-design.ir.json) | ![CMDB 模型设计](docs/assets/cmdb-model-design.svg) |
| **超融合监控功能架构** | 四层功能矩阵、亮黄/荧光绿配色收敛、修正副标题折行与命名规范 | [hyperconverged-monitoring-architecture.ir.json](examples/hyperconverged-monitoring-architecture.ir.json) | ![超融合监控功能架构](docs/assets/hyperconverged-monitoring-architecture.svg) |
| **Agent 部署拓扑架构** | 从拥挤的“一页两图”拆分为独立网络拓扑图，清晰区分 Proxy 纳管区与直连区 | [agent-deployment-topology.ir.json](examples/agent-deployment-topology.ir.json) | ![Agent 部署拓扑](docs/assets/agent-deployment-topology.svg) |
| **自动化平台四层引擎架构** | 四层联动、判断菱形、并行分支与分组总线，修正拼写并移除多余孤立箭头 | [automation-engine-architecture.ir.json](examples/automation-engine-architecture.ir.json) | ![自动化引擎架构](docs/assets/automation-engine-architecture.svg) |
| **DevOps 持续集成/部署流程** | 清理重复节点与孤立图标、剥离右侧界面截图、保留双向流转 | [devops-cicd-flow.ir.json](examples/devops-cicd-flow.ir.json) | ![DevOps CI/CD 流程](docs/assets/devops-cicd-flow.svg) |
| **diagram-agent 产品架构** | 文字生图样板：双核心高亮、已落地能力与扩展外壳虚线区分 | [diagram-agent-architecture.ir.json](examples/diagram-agent-architecture.ir.json) | ![diagram-agent 架构](docs/assets/diagram-agent-architecture.svg) |
| **Elevo 产品功能总架构（1/3）** | 长白皮书成套拆图：面向客户的平台全景与双核心卖点 | [elevo-functional-architecture.ir.json](examples/elevo-functional-architecture.ir.json) | ![Elevo 功能总架构](docs/assets/elevo-functional-architecture.svg) |
| **Elevo AI 编程工程闭环（2/3）** | 面向研发团队：痛点、五步规约闭环、独立验证与 Harness 保障 | [elevo-ai-coding-loop.ir.json](examples/elevo-ai-coding-loop.ir.json) | ![Elevo AI 编程闭环](docs/assets/elevo-ai-coding-loop.svg) |
| **Elevo 部署与开放生态（3/3）** | 面向技术/运维：容器组件端口、三类插件、MCP 与内网镜像 | [elevo-deployment-ecosystem.ir.json](examples/elevo-deployment-ecosystem.ir.json) | ![Elevo 部署与生态](docs/assets/elevo-deployment-ecosystem.svg) |

## 快速上手

### 1. 环境安装

```bash
python3 -m venv .venv
.venv/bin/pip install -e .
```

### 2. 通过统一命令行（`diagram-agent`）调用

所有子命令均支持 `--json` 输出稳定结构，方便外部程序调用：

```bash
# 1. 读取旧 PPT / .ppt / .pdf / 截图，自动过滤水印并分诊出架构图页
.venv/bin/diagram-agent ingest 你的文件.pptx -o tmp/evidence.json

# 2. 从品牌 Logo 或主色值生成安全配色主题
.venv/bin/diagram-agent theme --logo path/to/logo.png -o tmp/brand.theme.json

# 3. 校验设计底稿规范并运行几何与可读性体检
.venv/bin/diagram-agent lint examples/cmdb-functional-architecture.ir.json

# 4. 一键编译为高清矢量图和/或原生可编辑 16:9 PPT
.venv/bin/diagram-agent render examples/cmdb-functional-architecture.ir.json \
  --svg dist/cmdb.svg \
  --pptx dist/cmdb.pptx \
  --theme enterprise_blue

# 5. 导出高清预览图用于视觉验收
.venv/bin/diagram-agent preview dist/cmdb.pptx -o tmp/preview
```

### 3. 一键接入 MCP 服务

可直接在 Claude Code、Cursor、Codex 或 Gemini CLI 中注册（免安装直接启动方式与完整参数说明见 [docs/integration-guide.md](docs/integration-guide.md)）：

```json
{
  "mcpServers": {
    "diagram-agent": {
      "command": "/path/to/diagram-agent/.venv/bin/diagram-agent-mcp",
      "args": []
    }
  }
}
```

### 4. 运行自动校验与契约测试

```bash
.venv/bin/python tools/validate-fixtures.py
.venv/bin/python tools/test_v05_contract.py
```

## 文档导航

- 系统架构：[docs/architecture.md](docs/architecture.md)
- Agent 证据与确认闭环：[docs/agent-loop.md](docs/agent-loop.md)
- 产品边界与设计原则：[docs/product-decisions.md](docs/product-decisions.md)
- 对外 CLI / MCP 接入指南：[docs/integration-guide.md](docs/integration-guide.md)
- 版本演进记录：[CHANGELOG.md](CHANGELOG.md)
