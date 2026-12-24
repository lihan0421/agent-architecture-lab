# Agent Architecture Lab —— 标杆 Agent 架构深度研习中心

> 🌐 **在线交互研习中心（推荐）**：**[https://lihan0421.github.io/agent-architecture-lab/](https://lihan0421.github.io/agent-architecture-lab/)**

本仓库致力于把当今最具代表性的标杆 Agent 系统掰开揉碎讲成大白话：**真实源码 / 官方公开文档核验 + 2x Retina 精绘架构图 + 纯 Python 标准库零依赖可运行实战框架 + 自动化行为契约测试**。

## 研习专题目录

| 序号 | 专题 | 定位与核心亮点 | 在线阅读 | 单页 Markdown | 实战框架 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **01** | **[Hermes Agent (v1.0.6)](01-hermes-agent/)** | 通用自治 + 闭环自进化（43 阶段 Turn Loop、Prompt Cache 锁、两阶段压缩、FTS5、SKILL/Curator、网关双守卫） | [在线浏览](https://lihan0421.github.io/agent-architecture-lab/01-hermes-agent/) | [`HERMES_AGENT_DEEP_DIVE.md`](01-hermes-agent/HERMES_AGENT_DEEP_DIVE.md) | `01-hermes-agent/mini_hermes/` |
| **02** | **[OpenAI Codex CLI (codex-rs)](02-openai-codex/)** | Rust 高性能安全编码内核（SQ/EQ 双队列、V4A 原子补丁、OS 原生沙箱、ExecPolicy、Guardian 审查、消息看板） | [在线浏览](https://lihan0421.github.io/agent-architecture-lab/02-openai-codex/) | [`CODEX_DEEP_DIVE.md`](02-openai-codex/CODEX_DEEP_DIVE.md) | `02-openai-codex/mini_codex/` |
| **03** | **[Google Antigravity](03-antigravity/)** | Agent-First 多端编排平台（Orchestrator 双模型、Artifacts 审查 UX、5 级发现与渐进披露、MCP Apps、Dynamic Workflows、Swarm） | [在线浏览](https://lihan0421.github.io/agent-architecture-lab/03-antigravity/) | [`ANTIGRAVITY_DEEP_DIVE.md`](03-antigravity/ANTIGRAVITY_DEEP_DIVE.md) | `03-antigravity/mini_antigravity/` |

## 仓库结构

```text
agent-architecture-lab/
├── index.html                  # 研习中心门户页（GitHub Pages 首页）
├── README.md                   # 本总览说明
├── shared/
│   ├── diagram_kit.py          # 公共 Headless Chrome 自动测高 2x Retina 渲染引擎
│   └── build_book.py           # 公共单页 Markdown + 交互 HTML 编译器
├── 01-hermes-agent/            # 专题 01：Hermes Agent（12 章 + 导读、30 张图、Mini-Hermes、11 项单测）
├── 02-openai-codex/            # 专题 02：OpenAI Codex CLI（10 章 + 导读、18 张图、Mini-Codex）
└── 03-antigravity/             # 专题 03：Google Antigravity（10 章 + 导读、18 张图、Mini-Antigravity）
```

## 一键运行全部 3 套实战框架（零第三方依赖）

```bash
git clone https://github.com/lihan0421/agent-architecture-lab.git
cd agent-architecture-lab

# 01 Hermes Agent
(cd 01-hermes-agent && python3 -m unittest discover -s tests -q && python3 -m mini_hermes.cli --demo code)

# 02 OpenAI Codex
(cd 02-openai-codex && python3 -m unittest discover -s tests -q && python3 -m mini_codex.cli --demo)

# 03 Google Antigravity
(cd 03-antigravity && python3 -m unittest discover -s tests -q && python3 -m mini_antigravity.cli --demo)
```
