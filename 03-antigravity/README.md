# 🪐 Google Antigravity 架构设计深潜（公开机制拆解 & 手搓实战）

基于 **100% 官方公开文档**（`antigravity.google/docs/*.md`、`releases.json`）与开源仓库 [`google-antigravity/antigravity-sdk-python`](https://github.com/google-antigravity/antigravity-sdk-python) 的工程级架构拆解教程。

- **文档基准版本**：App `v2.43.0` (2026-12-22) · CLI `v1.5.30` (2026-12-12) · IDE `v2.10.0` (2026-12-04) · SDK `v0.1.24` (2026-11-16) · Gemini Helium (2026-12-18)
- **章节规模**：序言 + 10 章（共 11 篇），配 **18 张** 2x Retina 高清架构图解
- **实战代码**：纯 Python 标准库零依赖 [`mini_antigravity/`](mini_antigravity/)（6 模块）+ [`tests/test_mini_antigravity.py`](tests/test_mini_antigravity.py)（13 项行为契约测试全绿）

## 快速体验

```bash
# 运行 13 项自动化行为契约测试
python3 -m unittest discover -s tests -v

# 运行零 API Key 全链路架构演示
python3 -m mini_antigravity.cli --demo
```

## 阅读入口

- **交互式单页电子书（暗色模式 / 实时搜索 / 灯箱放大）**：[`index.html`](index.html)
- **合集版单文件 Markdown**：[`ANTIGRAVITY_DEEP_DIVE.md`](ANTIGRAVITY_DEEP_DIVE.md)
- **分章阅读**：[`chapters/`](chapters/)
  - [`00-preface.md`](chapters/00-preface.md) — 序言与完整性声明
  - [`01-antigravity-panorama-and-swimlane.md`](chapters/01-antigravity-panorama-and-swimlane.md) — 全景图与端到端 12 步泳道
  - [`02-orchestrator-and-models.md`](chapters/02-orchestrator-and-models.md) — Orchestrator 双模型协作与模型矩阵
  - [`03-artifacts-and-verification-ux.md`](chapters/03-artifacts-and-verification-ux.md) — Artifacts 透明协作层
  - [`04-customizations-and-progressive-disclosure.md`](chapters/04-customizations-and-progressive-disclosure.md) — 5 层定制发现与渐进披露
  - [`05-mcp-mcp-apps-and-browser.md`](chapters/05-mcp-mcp-apps-and-browser.md) — MCP Apps 与内置浏览器验证闭环
  - [`06-multi-agent-patterns-and-workflows.md`](chapters/06-multi-agent-patterns-and-workflows.md) — 多智能体编排四象限
  - [`07-permissions-sandbox-and-trust.md`](chapters/07-permissions-sandbox-and-trust.md) — 安全与信任三支柱
  - [`08-python-sdk-and-surfaces.md`](chapters/08-python-sdk-and-surfaces.md) — 开源 Python SDK 深度拆解
  - [`09-four-way-comparison-and-patterns.md`](chapters/09-four-way-comparison-and-patterns.md) — 四大架构横向对比与 10 条黄金模式
  - [`10-build-your-own-mini-antigravity.md`](chapters/10-build-your-own-mini-antigravity.md) — 手搓实战 Mini-Antigravity

## 重新生成图解与电子书

```bash
# 重新渲染 18 张 2x Retina PNG 图解
python3 scripts/generate_diagrams.py

# 在仓库根目录编译单页电子书
python3 shared/build_book.py \
  --project-dir 03-antigravity \
  --title "一文读懂 Google Antigravity 架构设计 —— 公开机制拆解与手搓实战" \
  --brand "🪐 Google Antigravity" \
  --subbrand "架构拆解 & 实战" \
  --out-md ANTIGRAVITY_DEEP_DIVE.md \
  --github-url "https://github.com/lihan0421/agent-architecture-lab/tree/main/03-antigravity" \
  --accent "#7C3AED" \
  --accent-soft "#F5F3FF"
```
