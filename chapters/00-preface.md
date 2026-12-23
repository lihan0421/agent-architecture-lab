![一文读懂 Hermes Agent 架构设计：从源码拆解到亲手构建通用 & Code Agent](../assets/diagrams/00-cover.png)

# 一文读懂 Hermes Agent 架构设计：从源码拆解到亲手构建通用 & Code Agent

> **读前一句话**：如果你读过 JasonBuildAI 的《一文读懂 Pi 架构设计》，一定会被那种「从全景到内核、把复杂 Agent Harness 讲透」的视角吸引。但看懂架构图和真正能自己写出一个生产级 Code Agent 或通用 Agent 之间，还隔着三座大山：**真实源码证据、线上踩坑不变量、以及一套可亲手运行的骨架代码**。本教程基于本机最新的官方源码 [`NousResearch/hermes-agent`](https://github.com/NousResearch/hermes-agent/tree/04033c29c63)（`v1.0.6`，commit `04033c29c63`），用 **10 章系统带读 + 24 张 2x Retina 精绘架构信息图 + 真实注释源码 + 零依赖可运行的 `Mini-Hermes` 实战框架**，带你从零打通「看懂 → 抄对 → 魔改 → 落地」全链路。

---

## 为什么选择拆解 Hermes Agent？

在 2026 年的开源 Agent 生态里，大多数人拆解的是极简 Coding Harness（例如几千行 TypeScript 的 CLI 编码器）。极简框架适合建立第一直觉，却很难回答真正决定一个 Agent 能不能「长期上线、跨端活着、越用越聪明」的工程难题：

- **成本难题**：连续跑 40 轮工具调用，为什么你的 API 账单暴涨 8 倍，而 Hermes 却能把 KV-Cache 命中率死死钉住？
- **可靠性难题**：模型突然返回空响应、限流 429、输出截断、上下文爆窗、甚至把同一个工具连续调用 10 次死循环时，谁来接盘？
- **多端难题**：同一份 Agent 核心，如何同时跑在 CLI、TUI、Electron 桌面端、Web 面板、IDE（ACP）以及 Telegram/Slack/Discord 等 **21 个聊天平台**上，而且不把业务逻辑复制 6 份？
- **自进化难题**：Agent 昨天踩过的环境坑，今天怎么不用重新踩？如何把「一次成功经验」变成可审计、可版本化、可自动归档的持久能力？
- **隔离与安全难题**：当一个长驻网关进程同时服务多个用户 Profile 时，如何保证 A 用户的 API Key 和 MCP 授权绝不会泄漏给 B 用户？当用户在 Slack 里发 `/approve` 时，为什么不能把它排在正在执行的工具任务后面？

**Hermes Agent `v1.0.6` 就是这些问题的集大成开源答案。** 截至当前快照（`04033c29c63`），它的真实规模如下：

| 核心子系统 | 真实目录 | Python 文件数 | 核心职责 |
| :--- | :--- | ---: | :--- |
| 执行内核与循环 | `agent/` + `run_agent.py` | 583 | `AIAgent` 外观、43 个 `turn_*.py` 阶段、缓存、压缩、记忆、子代理 |
| 模型协议注册表 | `providers/` + `plugins/model-providers/` | 4 + 37 插件 | `ProviderProfile` 声明式接入、主/辅双路由 |
| 工具与沙箱 | `tools/` + `terminal_backends/` | 300 + 53 | 注册表、BM25 `tool_search`、7 种终端后端、Python Kernel RPC、MCP |
| 持久化与检索 | `persistence/` + `persistence_assembly.py` | 189 | 领域 Protocol 契约、SQLite WAL（Schema v35）、FTS5 全文检索 |
| 消息网关与多端 | `gateway/` + `tui_gateway/` + `acp_adapter/` | 483 + 142 + 21 | 21 个平台适配器、双重消息守卫、流式交付四大契约 |
| 定时与自动化 | `cron/` | 71 | 自然语言定时任务、独立会话投递 |
| CLI 与插件治理 | `hermes_cli/` + `plugins/` | 1,075 + 314 | 交互 REPL、配置单一写入接缝、边界 Lint 与插件目录 |
| 评测与验证 | `evals/` | 178 | 50 个子目录的真模型探针与 A/B 回归基准 |

> **说明**：本教程所有源码路径与行号均来自官方仓库 [`NousResearch/hermes-agent`](https://github.com/NousResearch/hermes-agent/tree/04033c29c63)（只读引用，零重复拷贝）。

---

## 本教程相比参考文章的四大升级

参考文章《一文读懂 Pi 架构设计》（38,882 字 / 19 张图）在架构导读方面做得非常出色，但读者在读完后往往会有两个遗憾：**「没有一行真实代码」** 和 **「读完依然不知道第一行该怎么写」**。本教程在这四个维度上做了彻底升级：

1. **真实源码锚点与逐行注释**：不再停留在概念方框和文件名，而是把 `run_agent.py`、`agent/conversation_loop.py`、`agent/prompt_caching.py`、`agent/secret_scope.py`、`providers/base.py`、`tools/registry.py`、`persistence/sqlite/_schema_ddl.py` 等真实实现摘出来，讲清**为什么这行代码必须这样写**。
2. **24 张 2x Retina 精绘工程架构图**：每张图采用统一语义配色（蓝=模型/通信、青=执行内核、橙=工具/沙箱、紫=记忆/技能/存储、红=守卫/不变量、绿=验证/实战），标注真实源码路径与编号步骤，底部附一句话心智模型总结条。
3. **直击生产事故与设计权衡**：每一章都包含「为什么选 A 不选 B」的权衡表与真实线上踩坑复盘（例如 `pydantic-core 2.41.5` 非主线程 segfault、Slack 原生流重复消息事故、Chromium 子进程先杀导致的 SIGTRAP 崩溃、为什么 `SKILL.md` 严禁分页读取等）。
4. **附带零依赖可运行的 `Mini-Hermes` 实战框架**：位于本教程目录的 `mini_hermes/`（8 个纯 Python 标准库模块 + 11 项自动化契约测试 + `--demo code` / `--demo general` 双模式零 Key 演示），把全书最值钱的 8 个工程原语直接变成你能跑、能改、能扩展成自己产品的代码骨架。

---

## 怎么读这套教程最高效？

- **想快速建立全局观**：先看第 1 章的 3 张全景图 + 第 9 章的 Hermes vs Pi 横评表，30 分钟即可掌握现代 Agent Harness 的完整拼图。
- **想系统攻克源码**：按 **Ch.1 → Ch.2 → Ch.3 → Ch.4 → Ch.5 → Ch.6 → Ch.7 → Ch.8** 顺序精读，每章结尾的「可抄作业清单」可以直接变成你的架构设计检查表。
- **想立刻动手造自己的 Agent**：读完第 1 章后直接跳到第 10 章，先跑通 `python3 -m mini_hermes.cli --demo code` 和 `--demo general`，再带着问题回查前 8 章对应的源码深水区。

准备好咖啡，我们从 Hermes Agent 的全局全景与三条铁律开始。
