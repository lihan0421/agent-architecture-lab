![一文读懂 Hermes Agent 架构设计：从源码拆解到亲手构建通用 & Code Agent](assets/diagrams/00-cover.png)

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

---

# 总目录

- [一文读懂 Hermes Agent 架构设计：从源码拆解到亲手构建通用 & Code Agent](#一文读懂-hermes-agent-架构设计从源码拆解到亲手构建通用-code-agent)
  - [为什么选择拆解 Hermes Agent？](#为什么选择拆解-hermes-agent)
  - [本教程相比参考文章的四大升级](#本教程相比参考文章的四大升级)
  - [怎么读这套教程最高效？](#怎么读这套教程最高效)
- [第 1 章：全局架构全景与三大设计铁律](#第-1-章全局架构全景与三大设计铁律)
  - [1.1 Hermes Agent v1.0.6 全局架构全景](#11-hermes-agent-v106-全局架构全景)
  - [1.2 三大架构铁律：为什么 Hermes 不会越改越烂？](#12-三大架构铁律为什么-hermes-不会越改越烂)
  - [1.3 一核多端拓扑：One Core, Many Surfaces](#13-一核多端拓扑one-core-many-surfaces)
  - [1.4 真实目录导览：打开源码该从哪 6 个文件看起？](#14-真实目录导览打开源码该从哪-6-个文件看起)
  - [1.5 本章架构边界与可抄作业清单](#15-本章架构边界与可抄作业清单)
- [第 2 章：模型接入与双路由协议层（`providers/` + `auxiliary_client`）](#第-2-章模型接入与双路由协议层providers-auxiliaryclient)
  - [2.1 `ProviderProfile`：一次声明，七处自动复用](#21-providerprofile一次声明七处自动复用)
- [来源：providers/base.py (节选与语义注释)](#来源providersbasepy-节选与语义注释)
- [为什么要区分 None 和 OMIT_TEMPERATURE？](#为什么要区分-none-和-omittemperature)
- [- temperature=None       -> 使用调用方默认值（如 0.2 或服务端默认）](#temperaturenone---使用调用方默认值如-02-或服务端默认)
- [- temperature=OMIT_TEMPERATURE -> 某些推理模型(如 o 系列/特定网关)只要传了 temperature 字段就直接 HTTP 400！](#temperatureomittemperature---某些推理模型如-o-系列特定网关只要传了-temperature-字段就直接-http-400)
- [URL 主机名识别（默认从 base_url 推导）](#url-主机名识别默认从-baseurl-推导)
- [厂商专属消息预处理（如 Qwen 归一化为 list-of-parts 并注入 cache_control）](#厂商专属消息预处理如-qwen-归一化为-list-of-parts-并注入-cachecontrol)
- [厂商专属 extra_body（如 OpenRouter 路由偏好、Gemini thinking_config）](#厂商专属-extrabody如-openrouter-路由偏好gemini-thinkingconfig)
- [拆分顶层 kwargs 与 extra_body（例如 Kimi 把 reasoning_effort 放顶层，Qwen 拆成 enable_thinking/thinking_budget）](#拆分顶层-kwargs-与-extrabody例如-kimi-把-reasoningeffort-放顶层qwen-拆成-enablethinkingthinkingbudget)
- [每模型支持的推理档位词汇表（必须纯读缓存，因为在请求热路径上调用！）](#每模型支持的推理档位词汇表必须纯读缓存因为在请求热路径上调用)
- [返回 None=走默认，()=该模型不接受任何推理参数，tuple=合法档位用于 clamp](#返回-none走默认该模型不接受任何推理参数tuple合法档位用于-clamp)
- [在线模型目录抓取（默认 GET {models_url}/models；Bedrock/Anthropic OAuth/OpenRouter 可重写）](#在线模型目录抓取默认-get-modelsurlmodelsbedrockanthropic-oauthopenrouter-可重写)
  - [2.2 厂商协议差异：为什么不能只假设「所有厂商都兼容 OpenAI」？](#22-厂商协议差异为什么不能只假设所有厂商都兼容-openai)
  - [2.3 主推理与辅模型（`auxiliary_client.py`）双路由分离](#23-主推理与辅模型auxiliaryclientpy双路由分离)
  - [2.4 本章设计权衡与可抄作业清单](#24-本章设计权衡与可抄作业清单)
- [第 3 章：`AIAgent` 与 43 阶段 Turn Loop 执行内核](#第-3-章aiagent-与-43-阶段-turn-loop-执行内核)
  - [3.1 `run_agent.py` 与 `AIAgent` 内部解剖](#31-runagentpy-与-aiagent-内部解剖)
- [来源：run_agent.py:10-25 (真实源码)](#来源runagentpy10-25-真实源码)
- [修复在 git 写入新文件时被强杀的 `hermes update`！](#修复在-git-写入新文件时被强杀的-hermes-update)
- [来源：run_agent.py:144-148](#来源runagentpy144-148)
- [OpenRouter 预热线程整个进程只允许起一次，绝不能每个 AIAgent 实例起一次！](#openrouter-预热线程整个进程只允许起一次绝不能每个-aiagent-实例起一次)
  - [3.2 为什么 10 行 Agent Loop 会长成 43 个 `turn_*.py`？](#32-为什么-10-行-agent-loop-会长成-43-个-turnpy)
- [来源：agent/conversation_loop.py:1756-1796 (真实主循环源码)](#来源agentconversationlooppy1756-1796-真实主循环源码)
- [预检门控：预算/中断/主动裁剪](#预检门控预算中断主动裁剪)
- [重置本轮重试状态，生成可追踪的唯一 api_request_id](#重置本轮重试状态生成可追踪的唯一-apirequestid)
- [唯一核心分叉：有 tool_calls 走工具轮，无 tool_calls 走文本终态！](#唯一核心分叉有-toolcalls-走工具轮无-toolcalls-走文本终态)
  - [3.3 消息流四大铁律：为什么能跨 37 个模型不报 400？](#33-消息流四大铁律为什么能跨-37-个模型不报-400)
  - [3.4 同步循环 vs 异步事件循环：Hermes 为什么选同步？](#34-同步循环-vs-异步事件循环hermes-为什么选同步)
  - [3.5 可抄作业清单](#35-可抄作业清单)
- [第 4 章：上下文工程、Prompt Cache 保鲜与两层压缩引擎](#第-4-章上下文工程prompt-cache-保鲜与两层压缩引擎)
  - [4.1 Prompt 组装与 KV-Cache 命中原理](#41-prompt-组装与-kv-cache-命中原理)
- [来源：agent/prompt_caching.py:489-520 (真实源码)](#来源agentpromptcachingpy489-520-真实源码)
- [先彻底剥离上一轮/上一家厂商留下的旧装饰](#先彻底剥离上一轮上一家厂商留下的旧装饰)
- [1) 静态前缀断点：只在 system 的静态前半段挂 marker，易变后缀不占预算](#1-静态前缀断点只在-system-的静态前半段挂-marker易变后缀不占预算)
- [2) tools[] 断点：把整个工具数组钉在缓存前缀末尾](#2-tools-断点把整个工具数组钉在缓存前缀末尾)
- [3) 双滚动断点：在倒数 2 个已完成的事务末尾挂断点，保证增量命中！](#3-双滚动断点在倒数-2-个已完成的事务末尾挂断点保证增量命中)
  - [4.2 两层上下文压缩引擎：长任务续命流水线](#42-两层上下文压缩引擎长任务续命流水线)
  - [4.3 本章踩坑复盘与可抄作业清单](#43-本章踩坑复盘与可抄作业清单)
- [第 5 章：工具系统、六大终端沙箱、`execute_code` RPC 与多模态预算](#第-5-章工具系统六大终端沙箱executecode-rpc-与多模态预算)
  - [5.1 声明式工具注册与双轨分发架构](#51-声明式工具注册与双轨分发架构)
- [来源：agent/inline_tool_executors.py:434-446 (真实源码)](#来源agentinlinetoolexecutorspy434-446-真实源码)
  - [5.2 动态工具治理：BM25 检索、租户缓存与会话级门控](#52-动态工具治理bm25-检索租户缓存与会话级门控)
  - [5.3 六大终端执行沙箱与「父进程优先终止树」](#53-六大终端执行沙箱与父进程优先终止树)
- [来源：terminal_backends/backends.py:295-302 (真实源码)](#来源terminalbackendsbackendspy295-302-真实源码)
- [device 属于强绑定后端：永不允许静默回退到配置好的默认后端，](#device-属于强绑定后端永不允许静默回退到配置好的默认后端)
- [否则本来想跑在用户个人电脑上的命令会被误执行到云端服务器上！](#否则本来想跑在用户个人电脑上的命令会被误执行到云端服务器上)
  - [5.4 `execute_code` RPC：折叠多步工具链的「零上下文膨胀」大杀器](#54-executecode-rpc折叠多步工具链的零上下文膨胀大杀器)
  - [5.5 MCP 信任门控与多模态历史预算](#55-mcp-信任门控与多模态历史预算)
  - [5.6 可抄作业清单](#56-可抄作业清单)
- [第 6 章：持久化存储契约与闭环自学习引擎（Memory · Skills · Curator）](#第-6-章持久化存储契约与闭环自学习引擎memory-skills-curator)
  - [6.1 持久化架构：领域 `Protocol` 契约 + SQLite WAL](#61-持久化架构领域-protocol-契约-sqlite-wal)
  - [6.2 闭环自学习引擎：`MEMORY.md` · `SKILL.md` · `Curator`](#62-闭环自学习引擎memorymd-skillmd-curator)
  - [6.3 外部记忆引擎插件接口（`memory_provider.py` + `context_engine.py`）](#63-外部记忆引擎插件接口memoryproviderpy-contextenginepy)
  - [6.4 可抄作业清单](#64-可抄作业清单)
- [第 7 章：多 Agent 编排与子代理委派（`agent/subagents/`）](#第-7-章多-agent-编排与子代理委派agentsubagents)
  - [7.1 单任务与批处理：两种派发形态](#71-单任务与批处理两种派发形态)
  - [7.2 双角色授权：`leaf` vs `orchestrator`](#72-双角色授权leaf-vs-orchestrator)
  - [7.3 批处理交付的精巧设计：`group` 与单槽位计费](#73-批处理交付的精巧设计group-与单槽位计费)
  - [7.4 可插拔路由（`routes.py`）与失败关闭](#74-可插拔路由routespy与失败关闭)
  - [7.5 三个容易被忽视的生命周期细节](#75-三个容易被忽视的生命周期细节)
  - [7.6 可抄作业清单](#76-可抄作业清单)
- [第 8 章：消息网关、流式契约、Cron 隔离、插件边界与 Eval 评测体系](#第-8-章消息网关流式契约cron-隔离插件边界与-eval-评测体系)
  - [8.1 消息网关双重守卫：彻底根治 `/approve` 死锁](#81-消息网关双重守卫彻底根治-approve-死锁)
  - [8.2 流式交付四大契约：源自真实 Slack 重复消息事故](#82-流式交付四大契约源自真实-slack-重复消息事故)
  - [8.3 多 Profile 隔离、Cron 定时与配置安全接缝](#83-多-profile-隔离cron-定时与配置安全接缝)
- [来源：agent/secret_scope.py:245-276 (真实源码)](#来源agentsecretscopepy245-276-真实源码)
- [多路复用路由下未命中直接返回 default，绝不回落 os.environ 偷读别的租户的 Key！](#多路复用路由下未命中直接返回-default绝不回落-osenviron-偷读别的租户的-key)
- [只要开了多路复用却忘了绑 Scope，立刻抛异常炸出 Bug，绝不默默放行！](#只要开了多路复用却忘了绑-scope立刻抛异常炸出-bug绝不默默放行)
  - [8.4 插件生态边界守护与 Eval 评测工程体系](#84-插件生态边界守护与-eval-评测工程体系)
  - [8.5 可抄作业清单](#85-可抄作业清单)
- [第 9 章：巅峰横评（Hermes Agent v1.0.6 vs Pi v1.8.0）与 12 条黄金设计模式](#第-9-章巅峰横评hermes-agent-v106-vs-pi-v180与-12-条黄金设计模式)
  - [9.1 全维度架构横评矩阵](#91-全维度架构横评矩阵)
  - [9.2 从零打造你自己的 Agent：12 条黄金设计模式](#92-从零打造你自己的-agent12-条黄金设计模式)
- [第 10 章：从零手搓 `Mini-Hermes` 完整实战指南](#第-10-章从零手搓-mini-hermes-完整实战指南)
  - [10.1 马上跑起来：30 秒验证双模式端到端运行](#101-马上跑起来30-秒验证双模式端到端运行)
- [1. 运行全部 11 项行为契约测试（验证缓存锁定、压缩、FTS5、子代理隔离、宽限轮等）](#1-运行全部-11-项行为契约测试验证缓存锁定压缩fts5子代理隔离宽限轮等)
- [2. 零 API Key 体验完整 Code Agent 剧本（搜索 -> 读代码 -> 复现失败测试 -> 精准 Patch -> 复测通过 -> 沉淀 SKILL.md）](#2-零-api-key-体验完整-code-agent-剧本搜索---读代码---复现失败测试---精准-patch---复测通过---沉淀-skillmd)
- [3. 零 API Key 体验完整通用 Agent 剧本（写 USER.md -> FTS5 跨会话检索 -> 派发隔离 leaf 子代理 -> 写 MEMORY.md）](#3-零-api-key-体验完整通用-agent-剧本写-usermd---fts5-跨会话检索---派发隔离-leaf-子代理---写-memorymd)
- [例 1：接入 DeepSeek 做 Code Agent](#例-1接入-deepseek-做-code-agent)
- [例 2：接入本地 Ollama 做通用 Agent（主辅模型分离）](#例-2接入本地-ollama-做通用-agent主辅模型分离)
  - [10.2 八大模块逐个精讲：真实源码如何呼应前 9 章？](#102-八大模块逐个精讲真实源码如何呼应前-9-章)
- [摘自 mini_hermes/providers.py](#摘自-minihermesproviderspy)
- [摘自 mini_hermes/context.py](#摘自-minihermescontextpy)
- [摘自 mini_hermes/tools.py](#摘自-minihermestoolspy)
- [只有目标工具确实在当前活跃集合里时，才动态补上跨工具协同提示！](#只有目标工具确实在当前活跃集合里时才动态补上跨工具协同提示)
  - [10.3 11 项行为契约测试：像 Hermes 核心团队一样写测试](#103-11-项行为契约测试像-hermes-核心团队一样写测试)
  - [10.4 进阶改造路线：如何把 `Mini-Hermes` 变成你的专属王牌 Agent？](#104-进阶改造路线如何把-mini-hermes-变成你的专属王牌-agent)
  - [结语](#结语)

---

# 第 1 章：全局架构全景与三大设计铁律

> **本章一句话心智模型**：Hermes Agent 不是「一个大模型 + 几个脚本工具」的玩具，而是一套围绕 **「窄腰核心、字节稳定缓存、闭环自进化、一核多端」** 建造的通用 Agent 操作系统。

很多开发者在读一个超过 3,000 个文件的开源项目时，最大的恐惧是「迷失在目录树里」。这一章我们不钻任何函数细节，先用三张高清全景图建立你的 **上帝视角**：它由哪几层拼成？是什么纪律让它越长越大却没有烂掉？同一颗大脑又是怎么同时驱动 6 类完全不同的交互界面的？

---

## 1.1 Hermes Agent v1.0.6 全局架构全景

![Hermes Agent v1.0.6 全局架构全景与 10 章学习路线图](assets/diagrams/01-hermes-panorama.png)

如图 01 所示，整个 Hermes Agent 可以清晰地拆为 **「一条主链路脊柱（A）」** 和 **「三个纵向/横向支撑域（B/C/D）」**：

### A. 主链路运行时脊柱（Ch.1 ~ Ch.5）

这是用户发出一条消息后，请求垂直穿透的 5 层主干：

1. **交互入口与多端外壳（第 8 章）**：包括本地命令行 REPL（`cli.py`，1,852 行）、终端全屏 UI（`ui-tui/` + `tui_gateway/`）、Electron 桌面应用（`apps/desktop/`）、Web 控制台（`web/`，直接内嵌真实 TUI）、IDE 编辑器协议服务（`acp_adapter/`），以及连接 21 个聊天平台的消息网关（`gateway/`）。所有外壳都非常「薄」——它们只负责收消息、鉴权、渲染输出。
2. **执行内核（第 3 章）**：以 `run_agent.py`（1,644 行）作为对外门面（Facade），以 `agent/conversation_loop.py`（2,000 行）和 **43 个单职责 `agent/turn_*.py` 阶段模块** 作为核心引擎，控制预检、装配、调用重试、工具派发、压缩、终止门控与宽限轮收尾。
3. **上下文与缓存引擎（第 4 章）**：围绕 `agent/prompt_builder.py`、`agent/prompt_caching.py` 与 `agent/conversation_compression.py` 构建。它的核心任务是一对矛盾体——**平时拼命锁死前缀保住 KV-Cache，快爆窗时又必须安全无损地折叠历史**。
4. **工具与沙箱执行面（第 5 章）**：由 `tools/registry.py`（1,200 行）和 `tools/toolsets.py`（1,178 行）统管 300 个工具模块，向上连接 BM25 `tool_search` 与动态 Schema 重写器，向下接入 7 种终端后端（local/docker/ssh/modal/daytona/vercel_sandbox/device）、Python Kernel RPC（`execute_code`）、MCP 客户端以及视觉历史预算控制。
5. **模型协议与双路由层（第 2 章）**：通过 `providers/base.py` 的 `ProviderProfile` 声明式插件（37 个内置模型插件），把 OpenAI Chat Completions、Responses API（Codex）、Anthropic 原生协议、Bedrock、Vertex 全部归一化；并通过 `agent/auxiliary_client.py` 把昂贵的主推理模型与廉价的辅任务模型（压缩、标题、视觉、Curator）彻底分开。

### B. 存储与闭环自学习引擎（Ch.6）

Hermes 最不同于「一次性会话工具」的护城河就在这里：

- **持久化层**：`persistence/`（189 个文件）用领域 `Protocol` 契约隔离开 SQLite 驱动；生产后端采用 WAL 模式（`SCHEMA_VERSION = 35`），支持 `system_prompts` 哈希去重与 **SQLite FTS5 跨会话全文检索**。
- **自学习闭环**：长期事实与用户偏好写入 `MEMORY.md` / `USER.md`，可复用的操作规程（SOP）由 Agent 自主写成 `SKILL.md`（遵循 `agentskills.io` 规范），并由后台 `agent/curator.py` 跟踪 `.usage.json` 使用度，执行「活跃 → 陈旧 → 归档」的生命周期治理与快照回滚。

### C. 多 Agent 编排与定时调度（Ch.7 ~ Ch.8）

- **子代理委派（`agent/subagents/`）**：主 Agent 可通过 `delegate_task` 派出隔离上下文的 `leaf`（叶子工人）或受深度限制的 `orchestrator`（嵌套主管），把探索噪音消化在子会话里，只回收高密度摘要。
- **无人值守与租户隔离**：`cron/`（71 个文件）负责定时日报与巡检；`agent/secret_scope.py` 用 Python `ContextVars` 实现 Fail-Closed 的多 Profile 密钥隔离。

### D. 护城河与质量验证（Ch.8 ~ Ch.10）

- 靠 `scripts/boundary_lint.py` 锁死 Core 与插件的依赖边界；靠 `tests/ci/test_prompt_surface.py` 锁死默认 Prompt 面积不偷涨；靠 `evals/`（178 个文件、50 个子目录）运行真模型探针和 A/B 回归。
- 而在本教程的第 9~10 章，我们会把 Hermes 与 Pi v1.8.0 横向对比，并亲手跑通浓缩精华后的 `mini_hermes/`。

---

## 1.2 三大架构铁律：为什么 Hermes 不会越改越烂？

很多自研 Agent 在做到 1 万行代码后就陷入「修一个 Bug 冒出三个、改一条 Prompt 成本翻倍」的泥潭。Hermes 在根目录 `AGENTS.md` 中把三条顶层架构纪律写成了 **可被 CI 自动拒绝合并的硬规则**。

![Hermes Agent 三大架构铁律与静态护栏](assets/diagrams/02-design-principles.png)

### 铁律一：窄腰核心（The core is a narrow waist; capability lives at the edges）

为什么不能把每个好用的新工具都直接塞进 Core？Hermes 的源码注释说得极其直白：

> *Every model tool is sent on every API call, so the bar for a new core tool is high. New capability should arrive as a CLI command + skill, a service-gated tool, or a plugin — not as core surface.*

我们来算一笔工程账：假设一个工具的 JSON Schema 占 250 Tokens，而你的 Agent 默认带了 30 个核心工具，那么 **用户甚至还没说「你好」，每轮 API 请求就已经背负了 7,500 Tokens 的固定税收**。更糟的是，工具越多，模型选错工具或产生参数幻觉的概率呈超线性上升。

因此 Hermes 采取了类似互联网 TCP/IP 的「沙漏架构」——**腰部极窄（只放最基本的文件、补丁、搜索、终端、技能、委派原语），边缘极宽（通过 CLI、Skill、插件、MCP 无限扩展）**。为了防止开发者「顺手塞一个工具」，Hermes 甚至写了一个快照守卫测试 `tests/ci/test_prompt_surface.py`：任何修改默认 System Prompt 或 `tools[]` 的 PR，只要没重新生成并提交 `tests/fixtures/prompt_surface/` 快照（且获得 `hermes-agent-core` 批准），CI 直接亮红灯。

### 铁律二：Prompt Cache 神圣不可破坏（Per-conversation prompt caching is sacred）

这是从 Demo 跨入生产级 Agent 最容易忽略的成本生死线。现代大模型（Anthropic / OpenAI / DeepSeek / Qwen 等）都提供了 Prefix KV-Cache：只要你请求开头的字节序列与上一轮完全一致，缓存命中的输入 Token 价格通常会降到原价的 **1/10 ~ 1/5**，首字延迟（TTFT）也大幅下降。

反过来，**如果你在会话第 15 轮往 System Prompt 里悄悄塞了一句「当前时间：15:42:10」或重新加载了一次 `MEMORY.md`，前面 15 轮积累的 60,000 个 Token 缓存会瞬间全部作废！**

Hermes 对此立下了三条铁血规则：

1. **System Prompt 在整场会话生命周期内字节级稳定**（我们会在第 4 章看到它连子目录的 `AGENTS.md` 都宁愿附在 `tool` 返回体里，也不肯碰 System Prompt 一根寒毛）。
2. **任何改变 System Prompt 状态的斜杠命令（如安装新技能）默认延迟到下一会话生效**；只有用户显式传入 `--now`（如 `/skills install --now`）才允许当场重建。
3. **唯一被官方特许打破前缀缓存的操作只有上下文压缩（Compaction）**——因为不压缩就会直接爆窗报错，两害相权取其轻。

### 铁律三：Footprint Ladder（扩展足迹阶梯）

当你想给 Agent 加一个新能力时，Hermes 强制要求评审者按 **从 L1 到 L6 的阶梯** 逐级往下问「能不能在更外层解决？」：

| 层级 | 扩展手段 | 对 Core 的侵入度 | 适用场景 |
| :--- | :--- | :--- | :--- |
| **L1** | 扩展现有代码 / 已有工具参数 | 几乎为 0 | 已有能力的小幅增强 |
| **L2** | **CLI 命令 + `SKILL.md` 技能** | **0（零核心 Schema 增长）** | 90% 的垂直领域工作流（如部署、查询、PDF 处理） |
| **L3** | Service-Gated 工具（`check_fn`） | 极低（未配置时不可见） | 需要特定服务密钥或本地守护进程的能力 |
| **L4** | 独立 Plugin（`ctx.register_tool`） | 0（边界受 `boundary_lint` 保护） | 第三方集成、团队私有工具 |
| **L5** | Catalog MCP Server | 0（进程/协议隔离） | 已有成熟 MCP 生态的外部系统 |
| **L6** | **新增 Core Tool** | **最高（需 core 批准快照）** | 基础性、广谱刚需、无法由终端+文件+技能组合实现 |

> **给自研开发者的避坑建议**：如果你正在自己做 Code Agent 或通用 Agent，第一天就把 **L2（CLI + `SKILL.md`）** 当成默认扩展方式！你会惊讶地发现，模型读懂一个写好的 CLI 工具帮助文档 + 50 行 `SKILL.md` 的成功率，往往比你手写 15 个细碎的 JSON Tool Schema 更高，而且几乎零固定 Token 税。

### 把纪律变成 CI 规则，而不是口号

光靠文档里的「请大家注意」是管不住大型开源项目的。Hermes 把架构纪律直接写进了静态检查脚本（运行 `python scripts/check` 或 `just check`）：

- **`HX001`**：严禁硬编码 `~/.hermes` 路径，必须统一调用 `get_hermes_home()`（代码路径）或 `display_hermes_home()`（展示文本），确保多 Profile 互不干扰。
- **`HX002 / HX004 / HX005 / HX012`**：回合外回调、定时器、后台线程、RPC 方法必须显式绑定所属 Profile Scope，杜绝隐式读取启动进程的 `os.environ`。
- **`HX003`**：严禁通过 `argv` 子串猜进程身份，必须调用 `gateway.status.looks_like_gateway_command_line` 等标准判定函数。
- **`HX017`**：INFO 及以上日志严禁打印用户正文、邮箱、手机号、昵称（因为日志会随 `hermes debug share` 上传排障）。
- **`scripts/boundary_lint.py`**：禁止 Core 代码 import 任何具体的捆绑插件，插件也只能依赖发布的 `hermes_cli/data/plugin_api.json`。

---

## 1.3 一核多端拓扑：One Core, Many Surfaces

![一核多端拓扑：One Core, Many Surfaces](assets/diagrams/03-one-core-many-surfaces.png)

如果一个 Agent 最开始只写了 CLI 版本，后来想加桌面端和微信/Telegram 机器人，新手最容易犯的架构错误就是「在 CLI 里调一次 LLM、在 Bot 里再复制粘贴一套 Agent Loop」。三个月后，两边对 `/compress`、工具权限、流式回调、记忆写入的理解就彻底分裂了。

Hermes 的做法是 **「一核多端（One Core, Many Surfaces）」**：

- **唯一大脑**：CLI、TUI、Electron Desktop、Web Dashboard、IDE ACP、以及 21 个聊天平台，底层全部实例化同一个 `AIAgent` 核心，只是传入不同的 `platform` 标识（如 `"cli"`、`"telegram"`、`"desktop"`、`"cron"`）和表面适配器。
- **共享业务解析器**：例如 `/compress` 全部收敛到 `agent/conversation_compression_manual.py::compress_now()`；`/goal` 全部收敛到 `hermes_cli/goal_command.py::dispatch_goal_command()`。前端各端只负责解析自己的命令行参数、鉴权和渲染最终文本，**绝不允许再写第二套解析器**。
- **Web 面板直接内嵌真实 TUI**：非常有意思的工程克制——Hermes 的 `web/` 控制台并没有重新用 React 写一套聊天气泡去同步所有斜杠命令和审批状态，而是直接内嵌了真实的 TUI 终端体验，从根源上消灭了 UI 特性漂移。
- **Client 与 Backend 彻底解耦**：Hermes Desktop 可以连接四种后端——① 本地拉起子进程、② SSH 远端主机、③ URL + Token 直连、④ Hermes Cloud。因此，**不要假设「后端进程里有 `HERMES_DESKTOP=1` 环境变量就等于用户在用桌面 GUI」**（详情见第 5 章的 Session-Scoped Surface Gate）。

---

## 1.4 真实目录导览：打开源码该从哪 6 个文件看起？

如果你打算跟着本教程直接打开 [`NousResearch/hermes-agent`](https://github.com/NousResearch/hermes-agent/tree/04033c29c63) 读源码，下面是最省力的「黄金阅读顺序」：

```text
hermes-agent/
├── run_agent.py                      # ① 入口门面：AIAgent 类组装与对外接口
├── agent/conversation_loop.py        # ② 执行心脏：run_conversation() 主循环骨架
├── agent/prompt_caching.py           # ③ 成本防线：KV-Cache 断点规划与 Copy-on-Write
├── providers/base.py                 # ④ 模型协议：ProviderProfile 声明式插件基类
├── tools/registry.py                 # ⑤ 工具中枢：注册、check_fn 租户缓存与错误截断
├── persistence/sqlite/_schema_ddl.py # ⑥ 状态账本：SQLite Schema v35 与谱系 SQL
└── gateway/platforms/base.py         # ⑦ 网关防线：双重守卫与多平台适配器基类
```

---

## 1.5 本章架构边界与可抄作业清单

### 架构边界（Hermes 明确「不做」的事）

- **不在 Core 里内置具体第三方产品**：独立产品能力一律以外部插件仓库发布，不污染核心树。
- **不把非密钥配置放进 `.env`**：`.env` 只存放 API Key / Token / 密码；所有行为开关必须进 `config.yaml`。
- **不静默吞掉架构腐化**：通过 `just check`、工具发现检查、边界 Lint 与 Prompt 面积快照将违规扼杀在 PR 阶段。

### 可抄作业清单（做自己的 Agent 时立刻能用）

- [ ] 第一天就确定你的 **窄腰工具集**（Code Agent 核心 5 件套：`read_file`、`patch_file`、`write_file`、`search_files`、`run_terminal`），不要一上来堆 30 个工具。
- [ ] 把 **System Prompt 字节稳定** 写进第一条单元测试（直接校验多轮间 SHA-256 不变）。
- [ ] 用 **L2（CLI + `SKILL.md`）** 替代「动不动加新 Tool」。
- [ ] 如果未来计划支持 2 个以上入口（例如 CLI + 飞书/Telegram），把 Loop 和斜杠指令解析放在无 UI 依赖的核心包里，UI 只做薄壳。

---

# 第 2 章：模型接入与双路由协议层（`providers/` + `auxiliary_client`）

> **本章一句话心智模型**：不要在业务逻辑里散落 `if provider == "qwen": ... elif provider == "kimi": ...`；用声明式 **`ProviderProfile`** 把厂商差异收敛成插件，并把**昂贵的主推理模型**和**廉价的辅任务模型**彻底拆成两条路由。

几乎所有新手写的第一个 Agent 脚本，都直接 `from openai import OpenAI` 一把梭。刚开始一切美好，直到你同时想接入 Anthropic 原生 Prompt Caching、OpenAI Codex Responses API、Gemini 思考预算、DeepSeek/Kimi 推理强度参数、以及本地 Ollama/LM Studio —— 你的调用函数会迅速腐烂成 800 行的 `if/elif` 怪兽，而且每次加新模型都要改 7 个地方（鉴权、模型列表、健康检查、配置向导、URL 探测、上下文长度、请求体拼装）。

Hermes Agent `v1.0.6` 用 `providers/`（4 个核心文件）+ `plugins/model-providers/`（**37 个内置模型插件**）+ `agent/transports/` + `agent/auxiliary_client.py` 优雅地根治了这个问题。

![模型接入与双路由协议层：ProviderProfile + Transport + Aux 分离](assets/diagrams/04-provider-transport-layer.png)

---

## 2.1 `ProviderProfile`：一次声明，七处自动复用

打开 [`providers/base.py`](https://github.com/NousResearch/hermes-agent/blob/04033c29c63/providers/base.py)（924 行），你会发现 Hermes 对「一家推理厂商」的抽象既克制又精准——它就是一个 `ProviderProfile` 数据类 + 几个高内聚的钩子方法，加上一个非常聪明的哨兵对象 `OMIT_TEMPERATURE`：

```python
# 来源：providers/base.py (节选与语义注释)
OMIT_TEMPERATURE = object()  # 哨兵：严禁发送 temperature 字段！
# 为什么要区分 None 和 OMIT_TEMPERATURE？
# - temperature=None       -> 使用调用方默认值（如 0.2 或服务端默认）
# - temperature=OMIT_TEMPERATURE -> 某些推理模型(如 o 系列/特定网关)只要传了 temperature 字段就直接 HTTP 400！

class ProviderProfile:
    # URL 主机名识别（默认从 base_url 推导）
    def get_hostname(self) -> str: ...

    # 厂商专属消息预处理（如 Qwen 归一化为 list-of-parts 并注入 cache_control）
    def prepare_messages(self, messages: list[dict[str, Any]]) -> list[dict[str, Any]]: ...

    # 厂商专属 extra_body（如 OpenRouter 路由偏好、Gemini thinking_config）
    def build_extra_body(self, **ctx) -> dict[str, Any]: ...

    # 拆分顶层 kwargs 与 extra_body（例如 Kimi 把 reasoning_effort 放顶层，Qwen 拆成 enable_thinking/thinking_budget）
    def build_api_kwargs_extras(self, **ctx) -> tuple[dict[str, Any], dict[str, Any]]: ...

    # 每模型支持的推理档位词汇表（必须纯读缓存，因为在请求热路径上调用！）
    # 返回 None=走默认，()=该模型不接受任何推理参数，tuple=合法档位用于 clamp
    def supported_reasoning_efforts(self, model: str) -> tuple[str, ...] | None: ...

    # 在线模型目录抓取（默认 GET {models_url}/models；Bedrock/Anthropic OAuth/OpenRouter 可重写）
    def fetch_models(self, *, api_key: str) -> list[str]: ...
```

### 「一次声明，七处自动接线」的威力

在 `providers/__init__.py` 中，注册表采用 **惰性发现（lazy discovery）**：第一次调用 `get_provider_profile()` 或 `list_providers()` 时，自动扫描仓库内的 `plugins/model-providers/<name>/` 和用户私有的 `$HERMES_HOME/plugins/model-providers/<name>/`（后者支持私有覆盖）。一旦注册成功，下游 **7 个核心子系统** 会自动从同一份 `ProviderProfile` 读取数据，零重复维护：

| 下游消费方 | 自动获得的声明数据 |
| :--- | :--- |
| `hermes_cli/auth_plugin_providers.py` | 自动镜像到 `PROVIDER_REGISTRY`，接入统一鉴权流 |
| `hermes_cli/models.py` | 自动扩充 `CANONICAL_PROVIDERS` 并调用 `fetch_models()` |
| `hermes_cli/doctor.py` | 自动为所有 `auth_type="api_key"` 插件添加 `/models` 健康探测 |
| `hermes_cli/config.py` | 自动将插件 `env_var` 注入 `OPTIONAL_ENV_VARS` 向导 |
| `hermes_cli/runtime_provider.py` | URL 未命中时回退读取 `profile.api_mode` |
| `agent/model_metadata.py` | 通过 `profile.get_hostname()` 把域名反查为厂商名 |
| `agent/auxiliary_client.py` | 优先读取 `profile.default_aux_model` 作为默认辅模型 |
| `agent/transports/chat_completions.py` | 每次发包调用 `prepare_messages` / `build_extra_body` / `build_api_kwargs_extras` |

> **工程启示**：在设计自己的 Agent 框架时，即使你最初只接入 2 家模型（比如 DeepSeek 和 OpenAI），也强烈建议第一天就定义好 `ProviderProfile` Dataclass。等到你要接入第 3 家推理模型或私有 vLLM 集群时，你只需新增一个配置对象，主循环一行不用动。

---

## 2.2 厂商协议差异：为什么不能只假设「所有厂商都兼容 OpenAI」？

虽然市面上 80% 的平台号称「OpenAI 兼容」，但在真实生产环境（尤其是强工具调用 + 推理模型 + Prompt Cache 场景）里，厂商间的隐形坑多到令人发指。Hermes 在 `agent/transports/` 中把这些差异彻底收口，下面是最常见的 5 类协议裂痕与 Hermes 的解法：

| 差异维度 | 常见踩坑现象 | Hermes 的归一化做法 |
| :--- | :--- | :--- |
| **Temperature 参数** | 推理模型收到 `temperature=0.2` 直接返回 HTTP 400 | `OMIT_TEMPERATURE` 哨兵直接从 JSON Payload 移除该键 |
| **Reasoning 参数位置** | 有的放顶层 `reasoning_effort`，有的放 `extra_body.thinking`，且允许档位各异 | `build_api_kwargs_extras()` 拆分 + `supported_reasoning_efforts()` 缓存级 Clamp |
| **API 形态裂变** | Chat Completions vs OpenAI Responses API（Codex）vs 原生 Anthropic Messages vs Bedrock | 按 `api_mode` 分派到不同 Transport 模块，统一输出内部 `assistant` 消息（推理过程统一落到 `assistant_msg["reasoning"]`） |
| **缓存控制标记** | LiteLLM 某些路由在 `role: tool` 分片上挂 `cache_control` 会报错；切换厂商后旧标记会引发 400 | `prompt_caching.py` 每次发包前先 `_strip_prior_decoration()`，再按 `tool_part_markers` 与 `native_anthropic` 做 Copy-on-Write 装饰 |
| **Tool Call ID 格式** | 并行调用 ID 撞车、Responses API 缺少匹配 ID、跨模型续聊时 ID 格式不合法 | `uniquify_tool_call_ids()` + `deterministic_call_id()` + `_split_responses_tool_id()` |

### 真实线上血泪案例（来自 `pyproject.toml` 注释）

翻看 Hermes 根目录 [`pyproject.toml`](https://github.com/NousResearch/hermes-agent/blob/04033c29c63/pyproject.toml)，你会看到两段极其硬核的工程注释，简直是教科书级别的生产防御：

1. **非主线程调用 Responses API 段错误（Segfault）**：
   `pydantic-core 2.41.5`（由 `pydantic 2.12.5` 拉取）在**非主线程**执行 OpenAI SDK 的 Responses API（`codex_responses`）时会直接触发底层 **C/Rust segfault 进程崩溃**！Hermes 因此强制将 `pydantic` 精确锁定到 `==2.14.4`（引入 `pydantic-core 2.46.4`）。
2. **精确锁死依赖版本 `==X.Y.Z` 防供应链投毒**：
   Hermes 所有核心直接依赖全部禁用 `>=X,<Y` 区间语法，改用精确锁死 `==X.Y.Z` —— 原因是 2026 年 5 月发生 Mini Shai-Hulud 蠕虫攻击污染 `mistralai 2.4.6` 事件，如果使用范围依赖，在隔离前的数小时内所有新安装用户都会直接中招。并且遵循最小核心依赖原则：特定厂商 SDK（`anthropic`、`firecrawl-py`、`exa-py`）全部放进 optional extras，按需安装，缩小爆炸半径。

---

## 2.3 主推理与辅模型（`auxiliary_client.py`）双路由分离

这是一个**投入产出比极高、但 90% 的自研 Agent 都没做**的架构设计。

在一个成熟 Agent 的生命周期里，其实存在两种截然不同的 LLM 调用：

1. **主推理调用（Main Turn）**：决定下一步调什么工具、定位复杂 Bug、写核心代码、综合多源证据做决策。这类调用**必须使用智商最高、定价最贵的主模型**。
2. **辅助侧路调用（Auxiliary / Side-LLM Work）**：
   - 上下文压缩摘要（`compression`）
   - 会话标题生成（`title generation`）
   - 跨会话检索总结（`session_search`）
   - 视觉图片解析（`vision`）
   - 向量嵌入（`embedding`）
   - 技能维护审阅（`curator`）

把所有这些「打杂任务」全丢给主模型，既慢又贵。Hermes 在 `agent/auxiliary_client.py` 中实现了统一的 **`_resolve_auto_route`** 解析器：用户在 `config.yaml` 的 `auxiliary:` 节点下，可以为**每一种侧路任务单独指定 `provider / model / base_url / reasoning_effort / fallback_chain`**！

### 关键安全细节：Aux 钩子与主回路事件严格隔离（`#79733`）

在 `auxiliary_client.py` 中，每一次真实的物理网络请求都通过 `_relay_sync_completion` / `_relay_async_completion` / `_relay_sync_stream` 漏斗发出，并触发独立的 **`pre_auxiliary_call` / `post_auxiliary_call`**（observer-only、fail-open，携带 `aux_task` 字段）。源码注释特别强调：

> **主循环的 `pre_api_request` / `post_api_request` 绝对不允许为 Aux 调用触发！**

为什么？因为如果你的 UI 进度条、迭代计数器、计费仪表盘或中间件监听了 `pre_api_request`，一次后台静默的标题生成或 Curator 评审就会错误地拨动主对话的步数计数器、污染用户看到的「第 N 次思考」状态，甚至把压缩摘要误记为主模型响应！

---

## 2.4 本章设计权衡与可抄作业清单

| 方案选择 | 优点 | 缺点 | 结论 |
| :--- | :--- | :--- | :--- |
| 硬编码 `OpenAI()` 客户端 | 上手快，10 行能跑 | 加第 2 家厂商立刻爆炸，无法隔离推理参数差异 | 仅适合 1 小时原型 |
| 通用厚抽象框架（如 LiteLLM 强耦合） | 覆盖厂商广 | 黑盒行为难控、错误栈深、缓存标记易被吞或乱改 | 适合网关代理，不适合追求极致可控的 Harness |
| **Hermes `ProviderProfile` + 轻量 `Transport` 适配** | 声明式插件、零条件阶梯、精确控制缓存标记与 `OMIT_TEMPERATURE` | 前期需要定义好约 6 个钩子方法 | **生产级 Agent 最佳平衡点** |

### 可抄作业清单

- [ ] 定义 `ProviderProfile` dataclass，至少包含 `name`, `base_url`, `api_key_env`, `default_model`, `aux_model`, `temperature`（支持 `OMIT_TEMPERATURE` 哨兵）, `prepare_messages()` 钩子。
- [ ] 第一天就引入 **`AuxiliaryRouter`**，哪怕你暂时把 `aux_model` 设成和 `default_model` 一样，只要路由点分开了，以后切便宜模型只需改一行配置就能省下 60%+ 的辅助开销。
- [ ] 确保辅任务调用使用独立日志/事件标记（如 `purpose="aux_compression"`），绝不混淆主循环步数统计。
- [ ] 对你的 `requirements.txt` / `pyproject.toml` 中的关键依赖使用精确版本锁定，防止上游突然升级触发 SDK 回归或供应链风险。

---

# 第 3 章：`AIAgent` 与 43 阶段 Turn Loop 执行内核

> **本章一句话心智模型**：最简 Agent Loop 只有 10 行 `while`；但生产级 Agent 的可靠性，**90% 都藏在溢出压缩、重试冷却、重复熔断、会话租约和宽限收尾这 43 个阶段模块里**。

如果说第 2 章解决了「怎么跟各种大模型说话」，第 3 章就是整套系统的心脏——Agent 是怎么真正**转起来**、怎么在连续执行几十轮工具时保持不死机、不死循环、不撞车、并且优雅收尾的？

这一章我们直接解剖 [`run_agent.py`](https://github.com/NousResearch/hermes-agent/blob/04033c29c63/run_agent.py)（1,644 行）、[`agent/conversation_loop.py`](https://github.com/NousResearch/hermes-agent/blob/04033c29c63/agent/conversation_loop.py)（2,000 行）以及它们周围 **43 个 `agent/turn_*.py` 单职责文件**。

---

## 3.1 `run_agent.py` 与 `AIAgent` 内部解剖

![run_agent.py 与 AIAgent 内部解剖](assets/diagrams/05-aiagent-anatomy.png)

初学者打开 `run_agent.py` 时可能会吓一跳：1,644 行，`AIAgent.__init__` 竟然接收约 60 个参数！但只要剥开外壳，你会发现它的组织极其克制：

### 1. 文件顶部的启动自愈（在 import 任何业务模块前）

`run_agent.py` 第 10~25 行做了一件非常体现「长期运行产品思维」的事：

```python
# 来源：run_agent.py:10-25 (真实源码)
try:
    import hermes_bootstrap  # Windows UTF-8 stdio + PM 环境激活；POSIX 下为 no-op
except ModuleNotFoundError as exc:
    if exc.name != "hermes_bootstrap" and not "hermes_bootstrap".startswith(f"{exc.name}."):
        raise

import sys
# 修复在 git 写入新文件时被强杀的 `hermes update`！
if "hermes_cli.main" not in sys.modules:
    from hermes_cli import _early_recovery
    if _early_recovery.restore_interrupted_pull():
        _early_recovery.relaunch_after_restore()
```

在还没加载其他可能已经处于半损坏状态的模块之前，先检查并自愈上次中断的更新。同时，文件里还藏着一个防止长驻 Gateway 泄漏线程的细节：

```python
# 来源：run_agent.py:144-148
_MAX_TOOL_WORKERS = 8

# OpenRouter 预热线程整个进程只允许起一次，绝不能每个 AIAgent 实例起一次！
_openrouter_prewarm_done = threading.Event()
```

### 2. Facade + 6 大 Mixin 拼装骨架

`AIAgent` 本身只是一个对外门面（Facade），对外暴露极简双入口：
- `chat(message) -> str`：极简同步问答封装。
- `run_conversation(user_message, system_message=None, conversation_history=None, task_id=None) -> dict`：完整控制面，返回 `{"final_response": ..., "messages": ...}`。

内部复杂性则按职责拆进 6 个核心 Mixin（由 `agent/agent_init.py::init_agent` 统一装配）：
- `TurnFacadeMixin`（`agent/turn_facade.py`）+ **`turn_facade_lease.py`**：进入主循环前强制抢占 **Session Turn Lease（会话回合租约）**，保证同一个 `session_id` 同一时刻只有一个 turn 持有写入权，彻底杜绝用户连发两句话或 Cron 并发插队导致的 DB 写冲突。
- `SessionPersistenceMixin`（`agent/session_persistence.py`）：对接 `persistence_assembly`。
- `CompressionFacadeMixin`（`agent/compression_facade.py`）：桥接上下文压缩器。
- `VisionMessagePrepMixin`（`agent/vision_message_prep.py`）：视觉消息预处理与历史预算。
- `ReasoningParamsMixin`（`agent/reasoning_params.py`）：跨厂商推理参数计算。
- `ClientLifecycleMixin` / `StreamDeliveryMixin`：连接池复用、流式分片回调与取消。

> **架构注记**：Hermes 根目录 `AGENTS.md` 里有一条有趣的自我反思——早期模块用了 Mixin，但现在的新代码更推崇「**collaborators are objects, not mixins**」（用组合对象替代多重继承 Mixin）。你在第 10 章的 `Mini-Hermes` 中就会看到我们直接用组合对象（`SessionStore`、`ContextCompressor`、`ToolRegistry`、`AuxiliaryRouter`）拼装，可读性更上一层楼。

---

## 3.2 为什么 10 行 Agent Loop 会长成 43 个 `turn_*.py`？

![Turn Loop 状态机全景：43 个 turn_*.py 如何编排一次完整回合](assets/diagrams/06-turn-loop-20-phases.png)

打开 [`agent/conversation_loop.py`](https://github.com/NousResearch/hermes-agent/blob/04033c29c63/agent/conversation_loop.py)，核心 `while` 循环其实短到令人舒适——因为它把每一个阶段的细节都委托给了独立的 `turn_*.py` 文件，并统一用 **`action` 返回协议**（`"next" | "continue" | "break" | "return"`）消灭了深层嵌套的 `if/else` 面条代码：

```python
# 来源：agent/conversation_loop.py:1756-1796 (真实主循环源码)
_prelude_action, _prelude_result = play_prelude(agent, s, prelude)
if _prelude_action == "return":
    return _prelude_result

while _prelude_action != "break" and allows_another_model_call(agent, s.api_call_count):
    if _run_phase(begin_iteration, agent, s).action == "break":
        break
    _run_phase(prepare_iteration, agent, s)
    _run_phase(route_change_offload, agent, s)
    _run_phase(assemble_api_request, agent, s)

    # 预检门控：预算/中断/主动裁剪
    _pg = _run_phase(run_preflight_gate, agent, s)
    if _pg.action == "return":
        return _pg.result
    if _pg.action == "break":
        break
    if _pg.action == "continue":
        continue

    _run_phase(announce_api_call, agent, s)

    # 重置本轮重试状态，生成可追踪的唯一 api_request_id
    s.api_start_time, s.retry_count, s.max_retries = time.time(), 0, agent._api_max_retries
    s._retry, s.finish_reason, s.response, s.api_kwargs = TurnRetryState(), "stop", None, None
    s.api_request_id = agent._current_api_request_id = f"{s.turn_id}:api:{s.api_call_count}"

    early_result = _run_api_retry_loop(agent, s)
    if early_result is not None:
        return early_result

    _rs = _run_phase(apply_retry_restarts, agent, s)
    if _rs.action == "break":
        break
    if _rs.action == "continue":
        continue

    try:
        _ri = _run_phase(normalize_model_response, agent, s)
        if _ri.action == "return":
            return _ri.result
        if _ri.action == "continue":
            continue
        # 唯一核心分叉：有 tool_calls 走工具轮，无 tool_calls 走文本终态！
        _v = _run_phase(
            run_tool_round if s.assistant_message.tool_calls else finish_text_response,
            agent, s
        )
```

读完这段源码，你应该立刻明白 Hermes 把循环拆成 43 个 `turn_*.py`（每个约 200~600 行）的真正用意：**当你今天要修一个「上下文溢出后重试失败」的 Bug 时，你只需要打开 `turn_overflow.py` 一个文件，而不需要在 8,000 行巨型文件里胆战心惊地滚动鼠标。**

### 43 个阶段模块的六大功能簇

| 阶段簇 | 代表文件 | 解决的核心生产问题 |
| :--- | :--- | :--- |
| **① 预检与装配** | `turn_preflight.py`, `turn_preflight_gate.py`, `turn_iteration_prep.py`, `turn_request_assembly.py`, `turn_proactive_prune.py`, `turn_scripted_prelude.py` | 抢先识别预算耗尽、用户中断、首轮脚本化预热工具轮，并在发包前主动做零成本工具输出裁剪 |
| **② API 调用与重试** | `turn_api_request.py`, `turn_api_call.py`, `turn_api_error.py`, `turn_retry_state.py`, `turn_retry_receipt.py` | 追踪每轮 `api_request_id`、凭证池轮换、429/5xx 指数退避、重试回执审计 |
| **③ 响应校验与归一化** | `turn_response_intake.py`, `turn_response_check.py`, `turn_empty_response.py`, `turn_truncation.py` | 处理模型偶发空输出、因 `max_tokens` 截断导致半截 JSON `tool_calls` |
| **④ 溢出与异常自愈** | `turn_overflow.py`, `turn_context_compaction.py`, `turn_recovery.py`, `turn_recovery_autorecover.py`, `turn_recovery_codex.py` | 真实溢出检测、最多 `max_compression_attempts=3` 轮压缩重试、耗尽后的等待退避自动恢复阶梯 |
| **⑤ 工具轮执行与计数** | `turn_tool_round.py`, `turn_tool_validation.py`, `turn_tool_tally.py` | Schema/参数校验、顺序或并发（最多 `_MAX_TOOL_WORKERS = 8`）调度、工具调用统计 |
| **⑥ 终止、收尾与观测** | `turn_stop_gates.py`, `turn_final_response.py`, `turn_finalizer.py`, `turn_interrupt_exit.py`, `turn_usage.py`, `turn_summary.py`, `turn_liveness.py`, `turn_explainers.py` | 终止门控、用量结算、中断占位符写入、活跃度心跳与结果解释 |

### 三个最值得偷师的「防崩绝招」

1. **一轮宽限收尾（`_budget_grace_call`）**：
   大多数入门 Agent 在 `iterations == max_iterations` 时直接抛异常或吐出一句冷冰冰的 `"Max iterations reached"`，前面 19 轮辛苦调研的信息全部白费！Hermes 的循环条件专门加了 `or self._budget_grace_call`：当预算耗尽时，它会**最后再给模型一次「不带任何工具」的宽限轮次**，强迫模型把手头已收集到的证据整理成最好的阶段性答复交还给用户。
2. **压缩超时硬刹车（`PRE_LLM_BLOCK_EXIT_REASON`）**：
   如果预检发现请求严重超长，调用压缩器又超时了，如果强行把未压缩的请求继续发给 LLM，只会陷入「超长 → 压缩超时 → 再发超长」的死循环账单黑洞。Hermes 直接返回 `PRE_LLM_BLOCK_EXIT_REASON` 优雅退出，绝不浪费一次必败的 API 调用。
3. **重复死循环熔断（`agent/repetition_guard.py`）**：
   模型有时会「鬼打墙」连续 5 次用完全相同的参数调用同一个失败的工具。`is_runaway_repetition()` 会识别重复模式并直接触发 `REPETITION_LOOP_INTERRUPTED` 安全停机。

---

## 3.3 消息流四大铁律：为什么能跨 37 个模型不报 400？

![消息流四大铁律：为什么 Hermes 能跨 37 个模型稳定运行？](assets/diagrams/07-message-flow-invariants.png)

打开 `agent/AGENTS.md`，你会看到所有 PR 评审都必须逐条核对的 **Message-flow invariants（消息流不变量）**：

1. **System Prompt 字节稳定**：整场会话全程一字节不改；唯一例外是上下文压缩。
2. **严格角色交替 + `/steer` 的唯一合法落位**：
   很多开发者想让用户在 Agent 执行工具的中途「插一句话纠偏方向」（Steering），最常见的两种错误实现是：
   - ❌ 直接 append 一条 `user` 消息导致 `user → user`（Anthropic / Gemini 直接报 HTTP 400）。
   - ❌ 把用户的纠偏文本强行拼接到刚刚落盘的 `tool` 消息末尾（这会破坏 **append-only 事实账本**，导致数据库里的历史和内存里发给模型的请求发生分裂！）。
   - ✅ **Hermes 的合法解法**：将 `/steer` 作为**一条独立的 `user` 行**追加在工具返回之后：
     ```text
     assistant(tool_calls) → tool(result) → user(/steer 纠偏) → assistant(...)
     ```
     这个序列在 OpenAI、Anthropic、Gemini、Codex 全链路 100% 合法，且内存与 SQLite 严格一致！
3. **动态内容全部走旁路通道**：
   - Skill 斜杠指令（`agent/skill_commands.py`）→ 注入 **`user` 消息**。
   - 子目录 `AGENTS.md` 提示（`agent/subdirectory_hints.py`）→ 附加到 **`tool` 返回体**（超出 `_MAX_HINT_CHARS = 32_000` 做头尾截断，仅记日志不发噪声警告）。
   - Cron 定时投递 → 跑在**独立隔离会话**里，绝不插进用户当前聊天历史打乱交替顺序。
4. **Tool Call 配对完整性与参数自愈**：
   入库与发包前，通过 `_repair_tool_call_arguments()` 修复模型偶发的残缺 JSON、`_sanitize_surrogates()` 清理非法 Unicode 代理项，并保证任何时刻都不存在孤儿 `tool` 消息或悬空的 `assistant(tool_calls)`。

---

## 3.4 同步循环 vs 异步事件循环：Hermes 为什么选同步？

对比 Pi（TypeScript 异步事件驱动 `agentLoop()`），Hermes 的主 Turn Loop **完全是同步阻塞的**（运行在独立线程/worker 里，通过队列、Event 和回调对外沟通）。

| 维度 | 同步 Turn Loop（Hermes） | 异步事件循环（Pi / JS 生态） |
| :--- | :--- | :--- |
| **调试与栈追踪** | 极清晰，标准 Python 堆栈一眼定位 | 跨 Promise/Generator 链稍复杂 |
| **中断与租约** | 轮间显式检查 `_interrupt_requested` + Lease | 依赖 `AbortSignal` 逐层透传 |
| **并发工具执行** | 局限于单轮内部 `ThreadPoolExecutor(max_workers=8)` | 原生 `Promise.all` |
| **状态一致性** | 天然串行，不易出现半截竞态污染 `messages[]` | 必须小心控制重入与事件顺序 |

**结论**：对于 Python 生态，把「单会话内部状态推进」保持为**同步状态机**，把「多会话/多平台并发与后台通知」交给外层的 Gateway `asyncio` 事件循环和线程池，是最不容易写出幽灵并发 Bug 的黄金组合！

---

## 3.5 可抄作业清单

- [ ] 主循环不要写成 500 行大函数：按 `preflight` → `request_assembly` → `api_call` → `tool_dispatch` → `compaction` → `finalize` 拆出独立阶段，并用统一动作枚举（`next / continue / break / return`）控制跳转。
- [ ] **必加预算宽限轮（grace call）**：最后一轮剥离 `tools`，让模型输出已得结论，绝不半途抛错浪费前面的 Token。
- [ ] **必加 `/steer` 合法队列**：攒到本轮工具全部返回后，以独立 `user` 行注入，不要篡改已落盘的 `tool` 行。
- [ ] **必加重复工具调用熔断器（`repetition_guard`）**：连续 N 次相同工具名+相同参数直接安全停机。
- [ ] **必加 Session Turn Lease**：防止用户快速连击或后台定时任务同时改写同一个会话。

---

# 第 4 章：上下文工程、Prompt Cache 保鲜与两层压缩引擎

> **本章一句话心智模型**：上下文工程是 Agent 的「内存管理操作系统」——平时靠 **Byte-Stable 静态前缀 + 双滚动检查点** 让 KV-Cache 命中率死守高位，逼近窗口上限时靠 **免费裁剪 → 安全切分 → 廉价摘要 → 确定性兜底** 四级漏斗无损续命。

如果问一个真正上线过 Agent 的工程师：「最烧钱、也最容易把长任务搞崩的模块是什么？」答案几乎 100% 是 **Context Management（上下文管理）**。

这一章我们深度拆解 Hermes Agent 的三把手术刀：[`agent/prompt_caching.py`](https://github.com/NousResearch/hermes-agent/blob/04033c29c63/agent/prompt_caching.py)（558 行）、[`agent/prompt_builder.py`](https://github.com/NousResearch/hermes-agent/blob/04033c29c63/agent/prompt_builder.py)（1,933 行）以及 [`agent/conversation_compression.py`](https://github.com/NousResearch/hermes-agent/blob/04033c29c63/agent/conversation_compression.py)（4,127 行）。

---

## 4.1 Prompt 组装与 KV-Cache 命中原理

![Prompt 组装与 KV-Cache 命中原理：把成本压低 5~10 倍的秘密](assets/diagrams/08-prompt-assembly-cache.png)

### 一笔残酷的 Token 账

假设你正在做一个 Code Agent，平均每次任务需要 **20 轮** 工具调用，System Prompt + Tool Schemas 占 6,000 Tokens，每轮工具返回平均新增 2,000 Tokens。第 20 轮时单次请求输入长度是 `6,000 + 19 × 2,000 = 44,000 Tokens`：

- **20 轮累计总输入 Token** ≈ `20 × (6,000 + 19,000) = 500,000 Tokens`（50 万！）。
- **无缓存 / 频繁破缓存**：你需要为全部 500,000 个输入 Token 全额买单，每次都要重算一遍注意力矩阵，TTFT 越来越慢。
- **有严格 Prefix Caching**：只有第 1 轮的 6,000 和每轮新增的 2,000 需要全价计算（总计仅 `44,000`），剩下 **~456,000 Tokens（91%！）** 全部命中 KV-Cache，按 10% 计费仅等价于 45,600 全价 Token —— **整体输入成本直降 82%！**

### `build_prompt_cache_plan()` 真实源码精读

Hermes 在 [`agent/prompt_caching.py`](https://github.com/NousResearch/hermes-agent/blob/04033c29c63/agent/prompt_caching.py) 里把缓存规划做成了极具美感的 **Copy-on-Write 纯函数**：

```python
# 来源：agent/prompt_caching.py:489-520 (真实源码)
def build_prompt_cache_plan(
    api_messages: list[dict[str, Any]],
    tools: list[dict[str, Any]] | None, *,
    cache_ttl: str = "5m",
    native_anthropic: bool = False,
    static_system_prefix: str | None = None,
    direct_native_tool_cache: bool = False,
    tool_part_markers: bool = True,
    session_system_prompt: str | None = None,
) -> PromptCachePlan:
    """为单次请求目标构建 Copy-on-Write 缓存分段，绝不污染原始对话历史。"""
    planned_tools = strip_anthropic_tool_cache_control(tools)
    if not direct_native_tool_cache or not planned_tools:
        planned_messages = apply_anthropic_cache_control(
            list(api_messages or []), cache_ttl=cache_ttl,
            native_anthropic=native_anthropic,
            static_system_prefix=static_system_prefix,
            tool_part_markers=tool_part_markers,
            session_system_prompt=session_system_prompt,
        )
        return PromptCachePlan(messages=planned_messages, tools=planned_tools)

    # 先彻底剥离上一轮/上一家厂商留下的旧装饰
    messages = _strip_prior_decoration(list(api_messages or []))
    marker = _build_marker(cache_ttl)

    # 1) 静态前缀断点：只在 system 的静态前半段挂 marker，易变后缀不占预算
    if messages and isinstance(messages[0], dict) and messages[0].get("role") == "system":
        messages[0] = copy.deepcopy(messages[0])
        _apply_system_cache_markers(
            messages[0], marker, static_system_prefix,
            native_anthropic=True, mark_suffix=False, fallback_to_whole=False,
        )
    # 2) tools[] 断点：把整个工具数组钉在缓存前缀末尾
    planned_tools[-1]["cache_control"] = dict(marker)

    # 3) 双滚动断点：在倒数 2 个已完成的事务末尾挂断点，保证增量命中！
    for endpoint in _completed_transaction_endpoint_indexes(messages, native_anthropic=True)[-2:]:
        messages[endpoint] = copy.deepcopy(messages[endpoint])
        _apply_cache_marker(messages[endpoint], marker, native_anthropic=True)

    _split_unmarked_scaffolds(messages)
    return PromptCachePlan(messages=messages, tools=planned_tools)
```

这段不到 35 行的源码里藏着 **4 个顶级工程巧思**：

1. **Copy-on-Write 不污染历史**：先剥离旧标记，再在 `copy.deepcopy` 的单条消息副本上打标。这样用户中途从 Anthropic 切到 OpenRouter 再切回 LiteLLM，绝不会把上一家的私有 `cache_control` 字段带进下一家引发 HTTP 400。
2. **静态前缀与易变后缀物理分离**：即使某些信息必须在 `system` 内，也要切分出 `static_system_prefix` 与 volatile suffix，避免易变尾巴拖垮整块前缀缓存。
3. **双滚动端点断点（`[-2:]`）**：Anthropic 允许最多 4 个 `cache_control` 断点。Hermes 精打细算分配：**1 个给 `static_system_prefix` + 1 个给 `tools[-1]` + 2 个给最近两个已完成事务的末尾**。这样哪怕最新一轮失败重试或产生新分片，倒数第二个断点依然稳稳命中！
4. **LiteLLM 等中转网关兼容开关（`tool_part_markers=False`）**：某些代理路由在 `role: tool` 消息分片上挂 `cache_control` 会异常报错，一个布尔参数就能优雅降级。

### 观测每一次「意外破缓存」

光写好规划还不够，Hermes 在 `agent/conversation_loop.py` 中直接接入了两枚探针：
- `record_cache_break()`：非压缩原因导致前缀变化时记一次账。
- `record_prompt_rebuild()`：统计 System Prompt 被迫重建的频率。
- `effective_cache_ttl()`：按模型/厂商/路由自动在 `"5m"` 和 `"1h"` TTL 间择优。

### 项目上下文加载的安全红线（`agent/prompt_builder.py`）

另一个新手必踩的坑是**上下文文件加载**：
- Hermes **只在启动时从用户当前 CWD 加载 `AGENTS.md` 等项目文件**，并且严格受 `CONTEXT_FILE_MAX_CHARS`（或基于上下文窗口的动态上限 / `context_file_max_chars`）约束。
- **绝不加载 Hermes 安装目录自身的 `AGENTS.md` 当作项目上下文！**（想象一下用户只是在 Hermes 源码目录外运行 `hermes`，结果把开发指南全塞进普通对话里的灾难。）
- 当 Agent 在会话中途深入某个子目录读/改文件时，发现的子目录 `AGENTS.md` 绝不能回头改写 System Prompt，而是由 `agent/subdirectory_hints.py` **附着在该次 `tool` 返回结果末尾**（上限 `_MAX_HINT_CHARS = 32_000`，头尾截断，仅记日志不发噪声提示）。

---

## 4.2 两层上下文压缩引擎：长任务续命流水线

![两层上下文压缩引擎：让长任务连续跑几百轮而不爆窗](assets/diagrams/09-context-compression-pipeline.png)

就算缓存再省钱，模型物理上下文窗口（128k / 200k / 1M）也终究有填满的一刻——而且当上下文超过 ~50%~70% 时，很多模型会出现明显的注意力衰减（"Lost in the Middle"）。

Hermes 设计了 **内外双层触发 + 五步标准化流水线** 的压缩系统：

### 双层触发阈值

| 层级 | 触发位置 | 默认阈值 | 设计意图 |
| :--- | :--- | :--- | :--- |
| **外层兜底** | Gateway Session Hygiene（状态存 `gateway_hygiene_state`） | **85%** | 在多平台长驻对话两轮消息间隙提前扫除膨胀，防用户下句话直接爆窗 |
| **内层核心** | Agent `ContextCompressor` | **50%**（可按模型覆盖） | 主动保持上下文在模型高注意力区间；附带**溢出失败冷却期（cooldown）**，防止对已知超长请求空转重试 |

### 五步压缩流水线（性价比从高到低）

1. **阶段 1：零 LLM 裁剪旧工具输出（`turn_proactive_prune.py`）**
   - 在动手调摘要模型之前，**先扫一遍历史里又长又旧的 `tool` 返回体**（保留最近 N 条完整工具结果），把早期 5,000 行的搜索输出/测试日志替换成紧凑占位符（例如 `[pruned tool output: 18420 chars omitted; preview=...]`）。
   - **收益**：**零 API 成本、零延迟、零信息幻觉**，往往一次就能瞬间腾出 40%~70% 的窗口！
2. **阶段 2：选择合法安全切分点**
   - 保护头部 `system` 与尾部最近几轮活上下文。
   - **核心红线**：切分点**绝对不能落在 `assistant(tool_calls)` 和它对应的 `tool` 结果之间！** 一旦切开，下一轮 API 请求就会因为存在孤儿 `tool` 消息直接报 HTTP 400。
3. **阶段 3：调用 `auxiliary.compression` 廉价模型生成结构化摘要**
   - 把中间待折叠历史交给便宜快速的辅模型，生成保留「目标、已完成改动、修改文件列表、关键决策、剩余待办」的结构化摘要。
   - 如果配置了提供商原生压缩路径（如 Codex/Responses 原生 compaction），则优先走原生路径。
4. **阶段 4：Stall（卡死）重试与确定性兜底摘要**
   - 真实线上，摘要流有时会卡死或超时！Hermes 的降级梯非常严谨：
     - 首次 stall → 切换 `auxiliary.compression.fallback_chain` 重试一次。
     - 再次 stall（已经在冷却阶梯上）→ 启用**确定性回退摘要**（无需任何 LLM，纯程序提取预览骨架）走同一条提交管线完成折叠。
5. **阶段 5：In-Place 原地延续与租约围栏**
   - 写入 `_compressed_summary = 1` 标记，**保持单一稳定的 `session_id`**（对用户完全无感，不突然换掉会话 ID 导致桌面端/Telegram 断联）。
   - **并发红线**：源码明确要求 **`never a prune committed outside the lease/fence`** —— 所有裁剪和摘要提交都必须在会话租约保护下原子落盘，防止后台异步压缩把用户刚刚发出的新消息覆盖掉！

### 全端统一的 `/compress` 命令

CLI、Gateway、TUI、ACP 全部调用同一个入口 `agent/conversation_compression_manual.py::compress_now()`，共享一套参数解析（`here [N]` 指定切分位置、`focus` 聚焦主题、`--preview` 预览而不真改、`--aggressive` 激进压缩）。各端只负责渲染预览卡片和刷新 UI 状态。

---

## 4.3 本章踩坑复盘与可抄作业清单

### 三个最容易让自研 Agent 翻车的上下文坑

1. **在 System Prompt 里放 `datetime.now()`** —— 你以为只是贴心告诉模型今天几号，实际上每跨 1 秒/1 分钟就把前面所有缓存全部打碎！真需要日期，放在第一条 `user` 消息里，或者只精确到「日」（且会话内锁定不刷新）。
2. **用粗暴的 `messages = [messages[0]] + messages[-10:]` 滑动窗口** —— 只要 `messages[-10]` 刚好是一条 `tool` 消息，你的程序就会立刻收到 Anthropic/OpenAI 的 400 报错；更惨的是模型瞬间忘了自己 12 轮前改过哪个文件，开始重复改、覆盖修好的代码。
3. **只做 LLM 摘要，不做零成本工具裁剪** —— 80% 的上下文膨胀其实都是你 10 轮前 `cat` 的一个大文件或 `pytest` 的 600 行报错栈。先免费剪旧 `tool` 输出，很多任务根本不需要触发昂贵的 LLM 摘要！

### 可抄作业清单

- [ ] 把 **System Prompt SHA-256 指纹** 存进会话元数据，并在每轮发包前校验（直接抄第 10 章 `mini_hermes/agent.py`）。
- [ ] 在 `ContextCompressor` 里严格实现 **「Stage 1 免费裁剪旧工具 → Stage 2 安全切分点校验（不拆 `tool_call/tool`）→ Stage 3 辅模型摘要 → Stage 4 确定性回退」**。
- [ ] 如果使用 Anthropic/支持 `cache_control` 的网关，务必采用 **Copy-on-Write 剥离-重打标**，切勿直接 mutate `self.messages`。
- [ ] 子目录规则或动态技能指令一律走 **`user` / `tool` 旁路**，绝不回头篡改 `messages[0]`。

---

# 第 5 章：工具系统、六大终端沙箱、`execute_code` RPC 与多模态预算

> **本章一句话心智模型**：**工具系统决定了 Agent 手脚能伸多远，沙箱与预算决定了它不会把你的电脑炸掉、也不会把你的钱包烧穿。**

如果说 Turn Loop 是大脑的思考节奏，那 `tools/`（300 个 Python 文件）和 `terminal_backends/`（53 个文件）就是 Hermes Agent 的双手与安全护具。这一章我们要拆解 5 个真正区分「玩具脚本」和「工业级 Code / 通用 Agent」的硬核设计。

---

## 5.1 声明式工具注册与双轨分发架构

![工具系统全链路：从声明式注册到 Inline / Registry 双轨分发](assets/diagrams/10-tool-registry-and-discovery.png)

### 一、声明式注册 + 零漂移发现守卫

打开 [`tools/registry.py`](https://github.com/NousResearch/hermes-agent/blob/04033c29c63/tools/registry.py)（1,200 行），Hermes 的工具注册链条刻意设计成 **无循环依赖的单向 DAG**：

- `tools/registry.py` 顶部不 import 任何具体工具文件。
- 每个工具文件（例如已重构为包结构的 `tools/builtin/files/tool.py`，含 `v4a.py` 补丁解析、`fuzzy.py` 模糊匹配、`guards.py` 写入守卫、`lint.py` 语法检查）在 import 时调用 `registry.register(...)`。
- `tools/registry.py::_TOOL_MODULES` 显式列出所有内置工具模块名，**CI 脚本 `scripts/check_tool_discovery.py` 会扫描全仓库**：只要有哪个 `tools/` 文件顶层调用了 `registry.register()` 却忘了登记进 `_TOOL_MODULES`，立刻红灯报错！
- **统一返回契约**：所有工具 handler 必须返回 JSON 字符串；唯一例外是多模态工具（看图/截图），允许返回标准信封：
  ```python
  {"_multimodal": True, "content": [text_part, image_url_part], "text_summary": "..."}
  ```
- **错误体长度封顶**：真实源码常量 `_MAX_TOOL_ERROR_CHARS = 2048`、`_MAX_LOGGED_ERROR_CHARS = 8192`。就算某个 C 扩展抛出了 50KB 的调用栈，塞回模型上下文的也永远不会超过 2,048 字符，完整版只落本地 DEBUG 日志。

### 二、动态 Schema 重写：彻底消灭「跨工具幻觉引用」

这是一个极其老辣的提示词工程细节！在 `tools/AGENTS.md` 中有一条硬规定：

> **工具 A 的静态 Schema `description` 严禁点名其他 toolset 里的工具 B！**
> （例如浏览器工具不准在描述里写 *"prefer `web_search` for simple queries"*。）

原因很简单：在某些平台或缺少 API Key 的环境下，`web_search` 根本没加载；如果模型在浏览器工具描述里读到了 "`web_search`"，它就会**幻觉调用一个不存在的工具**导致报错。Hermes 的优雅解法是在 `tools/schemas.py` 的 `get_tool_definitions()` 里通过 **`_DYNAMIC_SCHEMA_REWRITERS`**，只有在运行时确认工具 B 真的存在于当前可用集合时，才动态补上这句跨工具协同提示！

### 三、Inline vs Registry 双轨分发（消灭漂移的 if/elif 链）

打开 [`agent/inline_tool_executors.py`](https://github.com/NousResearch/hermes-agent/blob/04033c29c63/agent/inline_tool_executors.py)（506 行），开篇注释直接点出了这次重构的历史教训：

> *These tools need live `AIAgent` state (stores, callbacks, session DB) and therefore bypass the tool registry. The table replaces two hand-maintained if/elif chains (`invoke_tool` and `execute_tool_calls_sequential`) that had drifted apart.*

原来顺序执行和并发执行各自维护了一套 `if name == "todo": ... elif name == "memory": ...` 链条，改了一个忘了改另一个，Bug 层出不穷！重构后全部收口成一张声明式派发表 `INLINE_TOOL_EXECUTORS`（含 `todo`、`memory`、`delegate_task`、`set_theme`、`tour`、`setup_mcp`、`video_read`），并统一套上 `_coerced()` 装饰器做参数强转、校验和 `hosted_tool_refusal()` 白名单检查：

```python
# 来源：agent/inline_tool_executors.py:434-446 (真实源码)
def _coerced(name: str, executor: InlineToolExecutor) -> InlineToolExecutor:
    def _exec(agent, args: dict, ctx: InlineToolContext) -> Any:
        from tools.context import hosted_tool_refusal
        if refusal := hosted_tool_refusal(name):  # 即使直调派发表也过同一套白名单
            return json.dumps({"error": refusal}, ensure_ascii=False)
        return call_with_arg_checks(
            registry.get_entry(name),
            coerce_tool_args(name, args),
            lambda checked: executor(agent, checked, ctx),
        )
    return _exec

INLINE_TOOL_EXECUTORS: dict[str, InlineToolExecutor] = {
    name: _coerced(name, executor) for name, executor in _RAW_INLINE_TOOL_EXECUTORS.items()
}
```

> **你自己的 Agent 也能立刻抄走的模式**：把工具分成两类——**① 需要活体 Agent 状态的工具**（内存、会话检索、子代理、UI 回调）走 Inline 派发表；**② 纯外部/可沙箱化工具**（文件、补丁、终端、搜索、MCP）走 ToolRegistry。双轨共用一套参数校验与 `on_tool_start` / `post_tool_call` 观察者钩子！

---

## 5.2 动态工具治理：BM25 检索、租户缓存与会话级门控

![动态工具治理：BM25 按需检索、多租户探测缓存与会话级门控](assets/diagrams/11-tool-search-and-surface-gate.png)

随着工具数量突破 50 个、甚至挂载了多个外部 MCP Server，三个隐形问题会立刻爆发：

1. **Prompt 塞爆**：`tools/tool_search.py` 引入了基于 **Snowball Stemming + BM25** 的轻量工具检索引擎，平时只暴露最核心的窄腰工具，冷门或大批 MCP 工具按需搜索加载，保持冷启动上下文线性可控。
2. **多租户探测串号**：`tools/registry.py::_check_fn_cache` 的缓存 Key **不是简单的 `fn`**，而是 **`(fn, hermes_home_key())`**！而且所有 `check_fn` 必须通过 `agent.secret_scope.get_secret()` 读取密钥，严禁裸调 `os.getenv()`，防止 A 用户的密钥可用状态被误缓存给 B 用户。
3. **Surface 能力属于「会话」，绝不属于「环境变量」**：
   看图 11 右侧那张真值表——当用户在 Electron 桌面端通过 `URL + Token` 或 `Hermes Cloud` 连接远端后端时，远端进程里根本没有 `HERMES_DESKTOP=1`；反过来，用户在桌面端内嵌终端里跑 `hermes --tui` 时，进程里有 `HERMES_DESKTOP=1`，但它其实是个纯终端会话！所以 Hermes 把 `desktop_ui` / `project` 工具放进独立 Toolset，由 GUI Gateway 根据**会话来源**动态折叠注入，绝不猜环境变量！

---

## 5.3 六大终端执行沙箱与「父进程优先终止树」

![终端执行沙箱矩阵：7 种内置后端与父进程优先终止树](assets/diagrams/12-terminal-backends-sandbox.png)

打开 [`terminal_backends/backends.py`](https://github.com/NousResearch/hermes-agent/blob/04033c29c63/terminal_backends/backends.py)，你会看到干净利落的表驱动分发，一行多余的 `elif` 都没有：

```python
# 来源：terminal_backends/backends.py:295-302 (真实源码)
_ENV_BUILDERS = {
    "local": _build_local_env,
    "docker": _build_docker_env,
    "modal": _build_modal_env,
    "daytona": _build_daytona_env,
    "vercel_sandbox": _build_vercel_env,
    "ssh": _build_ssh_env,
    "device": _build_device_env,
}
# device 属于强绑定后端：永不允许静默回退到配置好的默认后端，
# 否则本来想跑在用户个人电脑上的命令会被误执行到云端服务器上！
_BOUND_ENV_TYPES = frozenset({"device"})
```

除了支持本地、Docker、SSH、Modal、Daytona、Vercel Sandbox 与插件后端（如 Singularity/Apptainer）外，这里还有两个**血泪换来的生产级细节**：

### 细节 1：为什么终止进程必须「先杀父进程，再杀子进程」？

打开 [`terminal_backends/process_registry_termination.py`](https://github.com/NousResearch/hermes-agent/blob/04033c29c63/terminal_backends/process_registry_termination.py)（191 行）。很多开发者杀超时子进程时喜欢粗暴地把整个进程树从下往上先 `SIGTERM` 子进程——但在 Chromium / Electron 这类带监管器（supervisor）的程序上，**先杀 zygote 子进程会把一次正常的 `exit 0` 变成 `SIGTRAP` Core Dump 崩溃！**

Hermes 的 `_terminate_host_pid` 四步协议：
1. 快照记录完整后代 PID 树；
2. **只向记录的父进程发送 `SIGTERM`**；
3. 等待 `terminal.daemon_term_grace_seconds`，给父进程机会优雅关闭并回收自己的子进程；
4. 仅对忽略信号而存活的残留进程补发 `SIGTERM` → `SIGKILL`（最后才卸载 systemd scope）。

### 细节 2：子进程环境变量清洗（`served_profile_child_env`）

因为 Python 的 `contextvars` **不会跨越 `Popen` 进程边界**，所以任何为特定租户启动的终端命令、MCP stdio 子进程、`execute_code` 或子代理，都禁止直接 `os.environ.copy()`！必须经 `environments/local.py::served_profile_child_env()`：先用 `strip_launch_profile_env()` 剥离启动 Profile 的 `.env` 残留，再显式钉死目标 `HERMES_HOME` 与其专属密钥，最后经 `env_passthrough.py` 白名单透传。

---

## 5.4 `execute_code` RPC：折叠多步工具链的「零上下文膨胀」大杀器

![execute_code 零上下文膨胀机制：用 Python RPC 折叠多步流水线](assets/diagrams/13-code-execution-rpc.png)

如果你只学一个「能把自研 Code Agent 效率瞬间拉升 3 倍」的技巧，那就是 **`execute_code` Python Kernel RPC**（源码见 [`tools/code_kernel.py`](https://github.com/NousResearch/hermes-agent/blob/04033c29c63/tools/code_kernel.py)，1,255 行，以及远端版 `tools/code_kernel_remote.py`）。

对比一下同样一个任务——*「找出项目里 TODO 最多的前 5 个 Python 文件」*：

- **传统纯 JSON ReAct 模式**：搜索 → 返回 200 个路径 → 逐个 `read_file` → 20 个文件的全文全部塞进对话历史 → 5+ 次往返 RTT、20,000+ 中间 Token 账单，且垃圾文本永久污染上下文注意力！
- **Hermes `execute_code` RPC 模式**：模型只发 **1 次** 工具调用，写一段 6 行 Python 脚本，在持久 Python Kernel 里循环调用 `tools.search_files()` 与 `tools.read_file()`、在内存里完成计数排序，最后只 `print()` 出 5 行排行榜！**20 个文件的内容从未进入 LLM 上下文，节省 90%+ 中间 Token 与 3~5 倍延迟！**

同时，针对委派子代理启动的 Kernel，Hermes 用命名空间 `<parent-owner>::child::<child-session-id>` 进行隔离，在运行期间钉住以免被 `max_session_kernels` LRU 驱逐，退出时由 `shutdown_kernels_for_delegated_child()` 立即回收。

---

## 5.5 MCP 信任门控与多模态历史预算

![MCP 客户端信任门控与原生视觉嵌入历史预算](assets/diagrams/14-mcp-and-multimodal-budget.png)

1. **MCP 客户端（`tools/mcp/`）**：拆分为 `models / manager / connection / transport / handlers / policy / schema / errors`。其中最关键的安全防线是 **`_record_scope_trust()` 与 `_trust_gate_check()`**：信任状态严格按 **Profile Home** 分桶存储，租户 B **绝不允许** 自动继承租户 A 对同名 MCP Server 的授权确认！
2. **原生视觉嵌入预算（[`tools/vision_tools_history_budget.py`](https://github.com/NousResearch/hermes-agent/blob/04033c29c63/tools/vision_tools_history_budget.py)）**：
   很多做浏览器/GUI Agent 的人忽视了一个恐怖的事实：**只要把一张截图放进 `tool` 返回结果，它就永远躺在对话历史里，后续每一轮 API 调用都会把这张图再重传一遍！**
   Hermes 因此立下了两个全局闸门（浏览器截图与读图工具共用同一计数器，禁止各写一套）：
   - **体积目标钳制**：`_DEFAULT_EMBED_TARGET_BYTES = 256 * 1024`（256 KB），合法区间 `[64 KB, 4 MB]`。
   - **重复看图熔断**：Key 为 `(session_id, resolved_source)`（区域裁剪与原图共享计数！），防止子代理陷入「截图 → 看不清 → 再截图」的烧钱死循环。

---

## 5.6 可抄作业清单

- [ ] 工具出错时统一截断返回体（例如 `_MAX_TOOL_ERROR_CHARS = 2048`），绝不让巨型 Traceback 冲垮模型上下文。
- [ ] 把 **精准 `patch_file`** 做成默认编辑工具（要求 `target` 在文件中**恰好匹配 1 次**，匹配 0 次或多次直接拒绝），比整文件覆盖省 Token 且安全十倍。
- [ ] 终端工具务必加 `timeout` + `start_new_session=True` + **进程组先 `SIGTERM` 等待宽限期再 `SIGKILL`**（直接抄 `mini_hermes/tools.py`）。
- [ ] 准备做复杂 Code Agent 时，立刻加上 **`execute_code`（或 sandboxed QuickJS/Python RPC）**，让模型用代码编排多步检索与统计。
- [ ] 接入截图/视觉工具时，第一天就加上图片压缩目标字节上限（256 KB）与同源重复调用计数器。

---

# 第 6 章：持久化存储契约与闭环自学习引擎（Memory · Skills · Curator）

> **本章一句话心智模型**：真正的「越用越聪明」不是靠在线微调大模型权重，而是把对话事实放进 **SQLite WAL + FTS5 账本**、把用户偏好放进 **`USER.md` / `MEMORY.md`**、把可复用 SOP 沉淀成 **可完整读取、可修补、可回滚归档的 `SKILL.md`**。

大多数 AI 工具都有「金鱼记忆」——关掉窗口重新开一轮，昨天花了半小时才教会它的部署命令、代码风格偏好和踩坑记录全部归零。Hermes Agent 最让人上瘾的体验，是它用**非常朴素、透明、人类也能直接用 VS Code 打开审阅的文件与数据库**，构建出了一套扎实的**闭环自学习系统**。

---

## 6.1 持久化架构：领域 `Protocol` 契约 + SQLite WAL

![持久化架构：Protocol 契约、SQLite WAL 读写分离与谱系建模](assets/diagrams/15-persistence-architecture.png)

### 一、为什么业务代码禁止直接 `import sqlite3`？

打开 [`persistence/`](https://github.com/NousResearch/hermes-agent/tree/04033c29c63/persistence/)（189 个文件），Hermes 把存储层拆成两半：

- **上半层（纯契约，零驱动依赖）**：`persistence/core/`（包含类型化错误体系 `core/errors.py` 和 `StoreAdmin`）以及 5 个领域包：`conversation/`、`authority/`、`gateway/`、`housekeeping/`、`workers/`。它们只定义 `Protocol` 接口和数据记录类。
- **下半层（双实现）**：
  - 生产实现：`persistence/sqlite/`（SQLite WAL 模式，当前 **`SCHEMA_VERSION = 35`**）。
  - 测试实现：`tests/contracts/_reference/`（纯内存参考实现！同一套契约测试在 `backend` fixture 下同时跑 SQLite 和内存两端，既快又防语义漂移）。

上层所有调用方**只能通过 [`persistence_assembly.py`](https://github.com/NousResearch/hermes-agent/blob/04033c29c63/persistence_assembly.py)**（429 行）拿连接，而且按场景严格区分三扇门：

| 入口函数 | 使用场景 | 关键安全语义 |
| :--- | :--- | :--- |
| `open_persistence(profile_scope)` | 本进程管理自家 Profile 的库 | 可读写、可建库与执行 Schema 迁移 |
| `open_persistence_reader(target, patience_s)` | 跨进程或读取其他 Profile 的库 | **只读！绝不创建、迁移或修复**（注意保留 `-wal/-shm`，严禁用危险的 `immutable=1`） |
| `open_store_admin(path, read_only=True)` | 对无活体 Owner 的库做离线检查/快照 | 若后端不支持物理管理则显式返回 `AdminUnsupported` |

更狠的是，CI 守卫 `scripts/check --only backend-imports` 会扫描全仓库：只要业务文件绕过 `persistence_assembly.py` 偷偷 `import persistence.sqlite` 或直接调 `sqlite3`，立刻报错！

### 二、Schema v35 的四个绝妙表设计

打开 [`persistence/sqlite/_schema_ddl.py`](https://github.com/NousResearch/hermes-agent/blob/04033c29c63/persistence/sqlite/_schema_ddl.py)（1,215 行），下面这几张表非常值得做 Agent 的开发者直接抄作业：

```sql
-- 来源：persistence/sqlite/_schema_ddl.py:187-215 (真实源码节选)
-- 巧思 1：System Prompt 哈希去重，避免上万条会话重复存储同一份 10KB 提示词！
CREATE TABLE IF NOT EXISTS system_prompts (
    hash TEXT PRIMARY KEY,
    prompt TEXT NOT NULL
);

-- 巧思 2：sessions 表内置谱系字段（支持 branch / delegate / reset / compression 延续）
CREATE TABLE IF NOT EXISTS sessions (
    id TEXT PRIMARY KEY,
    runtime_revision INTEGER NOT NULL DEFAULT 0,
    runtime_generation INTEGER NOT NULL DEFAULT 0,
    source TEXT NOT NULL,
    session_key TEXT,
    model TEXT,
    model_config TEXT,           -- JSON 内保存 _branched_from / _delegate_from / _reset_from 谱系标记
    system_prompt_hash TEXT,
    parent_session_id TEXT,
    started_at REAL NOT NULL,
    ended_at REAL,
    end_reason TEXT,             -- 'compression' / 'branched' / 'session_reset' / 'idle' ...
    message_count INTEGER DEFAULT 0,
    tool_call_count INTEGER DEFAULT 0
);
```

- **巧思 3**：`messages` 表同时保存 `active`、`compacted`、`_compressed_summary`、`reasoning_details`、`api_content`、`display_metadata`、`tool_call_uid` —— 这样 UI 渲染、模型回放、压缩审计、轨迹导出共享同一份单一事实源，却互不干扰！
- **巧思 4**：`session_admissions`、`worker_executions`、`worker_receipts` 把后台异步执行与准入回执落盘，为重启后对账和幂等保护打牢地基。
- **巧思 5（防误删 SQL 谓词）**：`_non_continuation_child_sql()` 用递归 CTE 精确区分「真正的压缩续篇」与「分支/子代理/重置会话」，防止一次清理任务误删用户分叉出来的珍贵历史！

---

## 6.2 闭环自学习引擎：`MEMORY.md` · `SKILL.md` · `Curator`

![闭环自学习引擎：MEMORY + SKILL.md + Curator 生命周期](assets/diagrams/16-closed-learning-loop.png)

Hermes 把 Agent 的「长期知识」干净地切成了 **两层正交轨道**，绝不混为一谈：

| 轨道 | 载体 | 存什么 | 加载时机 |
| :--- | :--- | :--- | :--- |
| **事实与偏好（Memory）** | `MEMORY.md` / `USER.md` | 用户习惯、项目约定、环境路径、长期事实 | 启动时快照注入 System Prompt 静态区（会话中更新**下一会话生效**，保住 Prompt Cache！） |
| **过程与规程（Skills）** | `skills/<name>/SKILL.md` + `scripts/` | 多步排障 SOP、工具编排规范、领域操作手册（兼容 `agentskills.io`） | 启动时只放 **≤60 字符简介索引**；真正需要时通过 `skill_view` 按需加载**全文** |

> **为什么还要保留 SQLite FTS5 `session_search`？**
> 因为不可能把过去半年的 1,000 次对话全塞进 `MEMORY.md`！**`MEMORY.md` 存高密度结论，FTS5 存海量原始证据，辅模型负责总结召回**——这三者凑齐，才是真正实用的长期记忆架构。

### 为什么 `SKILL.md` 有 5 条看似苛刻的硬规范？

打开 [`skills/AGENTS.md`](https://github.com/NousResearch/hermes-agent/blob/04033c29c63/skills/AGENTS.md)，每条规范都是用真实模型犯过的蠢错换来的：

1. **`description` ≤ 60 字符、单句、句号结尾**：索引表里几十上百个技能排成列表，写得像小作文会严重稀释模型注意力、拉高每轮固定 Token 税。
2. **严禁在 `skill_view` 上加 `offset` / `limit` 分页！**
   这是全仓库重复强调了至少三次的铁律：**只要你给说明书类工具加了分页参数，大模型十有八九只读第 1 页就自信满满开始干活，直接跳过第 2 页里的安全警告和回滚步骤！** 宁可控制单个技能精炼在 ~100~200 行，也必须一次读完。
3. **正文引用原生工具名（反引号包裹）**：比如写 `search_files` / `patch` / `read_file`，而不是让模型退回到脆弱的 `grep` / `sed` / `cat` 管道。
4. **把复杂解析逻辑放进 `scripts/`**：不要让模型每次照着文字重新手写一遍正则解析器——给它一个稳定脚本路径，既省 Token 又稳 10 倍。
5. **严格审计 `platforms:` 声明**：脚本里凡是出现 `/tmp`、`fcntl`、`termios`、`osascript`、`systemctl` 等平台强绑定原语，必须在 frontmatter 里声明 OS 门控，优先用跨平台方案（`pathlib.Path`、`tempfile.gettempdir()`）。

### `Curator`（`agent/curator.py`）：给自进化加上「垃圾回收与回滚」

如果允许 Agent 无限制地往磁盘里写新 `SKILL.md`，半年后你的技能目录就会变成充斥着过期垃圾、重名冲突的坟场。Hermes 用 **`agent/curator.py`**（1,220 行）+ **`agent/curator_backup.py`** + **`tools/skill_usage.py`**（维护 `.usage.json`）实现了优雅的生命周期治理：

- **三态流转**：`active` →（超过 `stale_after_days` 无活动）→ `stale` →（超过 `archive_after_days`）→ `archived`（移入 `~/.hermes/skills/.archive/`）。
- **四大安全不变量**：
  1. **绝不物理删除**——归档（archive）是最高惩罚，随时可以 `hermes curator restore` 恢复。
  2. **仅管理 `created_by: "agent"` 技能**——人类写的内置技能和 Hub 安装的技能不在 LLM 自动评审范围内。
  3. **`pinned` 技能绝对免疫**——置顶技能豁免一切自动流转和 `delete`，但仍允许 Agent 通过 `patch` 继续改进它！
  4. **先快照再动刀**——每次运行前先用 `curator_backup.py` 打一份 `tar.gz` 备份，支持一键 `hermes curator rollback`；且 LLM 评审严格走 `auxiliary` 便宜模型。

---

## 6.3 外部记忆引擎插件接口（`memory_provider.py` + `context_engine.py`）

除了内置的 Markdown 记忆和 SQLite FTS5，Hermes 还抽象出了可插拔的 `MemoryProvider` ABC（`agent/memory_provider.py` + `agent/memory_manager.py`）和 `ContextEngine`（`agent/context_engine.py`），可无缝接入如 Honcho 等辩证式用户建模后端。

**关键生命周期细节**：会话结束时的记忆抽取回调 `on_session_end` 可能发生在回合结束、空闲驱逐、进程关闭或 `tui_gateway` 销毁等任意时刻；调用方**必须先显式绑定该会话所属的 Profile Scope**，而绝不能从 `os.environ` 猜测！记忆存储路径的唯一真相源永远是 `Path(_session_db.db_path).parent`。此外，记忆插件开后台线程必须使用 `spawn_context_thread()`（复制 `contextvars`），禁止裸 `threading.Thread()`。

---

## 6.4 可抄作业清单

- [ ] SQLite 必开 **`PRAGMA journal_mode=WAL;`**，并建一张 `system_prompts` 哈希去重表 + `messages_fts`（FTS5 + insert/update/delete 触发器）。
- [ ] 把长期知识分成 **`USER.md` / `MEMORY.md`（事实）** 和 **`SKILL.md`（过程）**，且会话中途写入默认下一会话才加载进 System Prompt（守住 KV-Cache！）。
- [ ] 技能读取工具 **`skill_manage(action="view")` 严禁分页**，一次性返回完整内容。
- [ ] 对 Agent 自动写入的记忆和技能加上基础安全扫描（拦截注入/危险命令）与字符上限，并记录 `.usage.json` 使用频次。

---

# 第 7 章：多 Agent 编排与子代理委派（`agent/subagents/`）

> **本章一句话心智模型**：子代理（Subagent）的第一价值不是「炫技多角色扮演」，而是**用隔离的临时上下文吞噬海量探索噪音，只把高密度的验证结论交还给主对话**。

当一个复杂任务需要同时「排查前端构建错误、翻阅 15 个后端文件、对比 3 篇 API 文档」时，如果在同一个主会话里顺序做完，你的上下文窗口很快就会塞满 80,000 Tokens 的垃圾中间日志，主模型注意力彻底涣散，而且串行执行慢如蜗牛。

Hermes 在 [`agent/subagents/`](https://github.com/NousResearch/hermes-agent/tree/04033c29c63/agent/subagents/)（核心模块：`spawn.py` 782 行、`batch.py` 686 行、`background.py` 1,608 行、`routes.py` 397 行）构建了一套非常成熟的 **`delegate_task` 委派体系**，把并发、角色、路由、中断和孤儿进程全部管得井井有条。

![多 Agent 编排：delegate_task 隔离、分层角色与可靠交付](assets/diagrams/17-subagent-delegation.png)

---

## 7.1 单任务与批处理：两种派发形态

`delegate_task` 支持两种清晰调用形态：

1. **单任务（Single）**：传入 `goal` + 可选 `context`、`toolsets`、`output_schema`。
2. **批量并行（Batch）**：传入 `tasks: [...]`，默认并发上限由 `delegation.max_concurrent_children`（默认 `10`）控制。

在交互方式上：
- 在支持异步接收完成通知的会话（如 Gateway）中，顶层调用可以立即返回一个 delegation ID，子代理跑完后通过 **async-delegation completion queue** 重新唤醒父会话汇报结果。
- 在不支持异步唤醒的环境或后台线程池已满时，会自动降级为同步等待摘要返回（且模型自己乱传的 `background` 参数会被忽略——是否后台运行由运行时策略决定，避免模型瞎猜！）。

---

## 7.2 双角色授权：`leaf` vs `orchestrator`

为了防止「子代理再开子代理再开孙代理」造成的指数级 Token 爆炸，Hermes 把子代理严格分成两种角色：

| 角色 | 默认启用 | 允许的工具变化 | 深度约束 |
| :--- | :--- | :--- | :--- |
| **`leaf`（叶子工人）** | **是（默认）** | **强制剥离** `delegate_task`、`clarify`、`memory`、`send_message`、`cronjob`；保留 `execute_code`、文件、搜索、终端 | 不能再派生子代理 |
| **`orchestrator`（嵌套主管）** | 否（需 `delegation.orchestrator_enabled`） | 保留 `delegate_task`，允许多层任务分解 | 受 `delegation.max_spawn_depth`（默认 `1`）硬限深；且 `depth > 0` 一律强制同步返回 |

特别值得点赞的是 **`leaf` 为什么要剥离 `memory` 和 `send_message`？**
- 剥离 `memory`：避免 10 个并发子代理同时向同一个 `MEMORY.md` 写互相矛盾的半成品事实。
- 剥离 `send_message` / `clarify`：避免 10 个子代理同时往用户的 Telegram 里发消息问问题造成灾难性刷屏！一切对外沟通和最终决策权必须收口在父 Agent 手里。

---

## 7.3 批处理交付的精巧设计：`group` 与单槽位计费

在 `agent/subagents/batch.py` 里有两个非常体现一线工程经验的设计：

### 1. `independent_completions` 与 `group` 字段

- **默认模式**：一批发出去 5 个子任务，等 5 个全跑完打包成 **1 个完成通知** 一起交给父 Agent。
- **开启 `delegation.independent_completions` 后**：按 `batch._units_of` 拆分为完成单元（completion units）——共享同一个 `group` 的任务合并汇报，未分组的任务**先完先报，互不拖累**！而且 `_build_dynamic_schema_overrides` 会在 Schema 里把 `group` 标成必填，强迫模型每次调用明确表达自己的交付意图，而不在 handler 里偷偷猜默认行为。

### 2. 同一次调用的所有单元共享 1 个 Pool Slot

假设并发池容量是 10，父 Agent 一次派了 5 个独立任务，如果不做处理，排队等待的单元可能会自己占满槽位甚至触发「卡死超时（stall timeout）」。Hermes 的规则是：
- 同一次 `delegate_task` 调用拆出的所有单元共享 **1 个 pool slot（`slot_key`）**，绝不能按单元数重复扣减并发容量！
- **Stall 计时器只在任务真正开始执行时启动**，排队期间绝不误判超时。

---

## 7.4 可插拔路由（`routes.py`）与失败关闭

通过 `delegation.backend` 配置（默认实现本身也是插件 `plugins/delegation/default`，核心里零特判！），你可以让子代理走与父会话完全不同的路由：
- 派给便宜快模型做初筛调研，主会话留给顶级模型做决策。
- 指定特定 `service_tier`（类似 `/fast`）。
- 甚至指定另一个隔离的 **`profile`**，让子代理在那个 Profile 的独立作用域里建连、抢租约并运行！

**失败关闭（Fail-Closed）原则**：如果配置的 `delegation.backend` 不可用，或者某个任务传了该后端不支持的参数，立刻返回清晰的 `TaskRoute.error`，**绝不允许静默回退到 `default` 后端**——因为你以为它跑在私有合规模型上，结果它偷偷把代码发给公网默认模型就惨了！

---

## 7.5 三个容易被忽视的生命周期细节

### 1. Stop 广播边界：普通打断 ≠ 杀死后台子代理

这是 Hermes 源码里一条极其明确的维护者裁定（Teknium ruling）：

- **用户按 Ctrl+C、Esc、点 Desktop/TUI 的 Stop 按钮、发送新消息打断、或 ACP `cancel`**：**只中断当前回合的同步子代理 `_active_children`！** 已派发的后台子代理（如 `/review`）与发起它的那轮对话已解耦，**默认继续存活**！
- **只有显式的 `/stop` 命令或会话关闭/重置**：才会调用 `background.interrupt_for_session()` 真正终止后台任务。

### 2. 子进程所有权交接（`process_manage(action="handoff")`）

如果一个子代理用 `terminal(background=true)` 拉起了一个开发服务器，然后子代理自己执行完毕退出了，那个 dev server 应该被杀掉还是留下？
- **默认**：子代理 teardown 时杀掉自己名下所有后台进程，并在结果中上报 `orphaned_processes` / `unread_completions`。
- **显式交接**：如果子代理确实希望把服务器留给父会话继续用，必须显式调用 `process_manage(action="handoff")`，在注册表锁下把 `ProcessSession.owner_task_id` 原子转移给父会话！

### 3. `output_schema` 容错：绝不丢弃子代理的劳动成果

如果父 Agent 要求子代理按某个 JSON Schema 返回，而子代理重试 1 次后格式还是差一点，很多拙劣框架会直接返回 `Error: invalid JSON` 把子代理跑了 5 分钟的调研心血全部扔进垃圾桶！Hermes 的做法非常务实：

> 保留 `status: "completed"` + 完整原文 `summary` + `schema_valid: false` + `schema_errors` + `schema_note` —— **把解析瑕疵如实交还给父模型决定是重试还是直接提取信息，绝不扔掉已经付过费的成果。**

---

## 7.6 可抄作业清单

- [ ] 哪怕是最简单的 Agent，也给它加一个 `delegate_task`：创建新 `MiniHermesAgent` 实例（**独立 `messages[]`、独立 `session_id`、记录 `parent_session_id`**），只把 `final_response` 文本包成 JSON 返回给父 Agent。
- [ ] 默认采用 **`leaf` 角色**：强制剔除 `delegate_task`（防无限递归）和 `memory_manage`（防并发写冲突）。
- [ ] 永远保留子代理失败/Schema 校验不通过时的原始文本摘要，不要一刀切丢弃。
- [ ] 如果使用线程拉起子代理，**记住用 `copy_context()` 复制 `contextvars`**，并在子代理退出时回收其专属 Kernel 与未交接进程。

---

# 第 8 章：消息网关、流式契约、Cron 隔离、插件边界与 Eval 评测体系

> **本章一句话心智模型**：决定一个 Agent 能不能从「本地极客玩具」变成「7×24 小时在线服务」的，往往不是推理循环本身，而是**双重守卫防死锁、流式交付防重复、多租户 Fail-Closed 防串密、以及用 CI/Eval 守住边界**。

前面 7 章我们拆解了一颗强大的单机 Agent 大脑。这一章我们拉远镜头，看 Hermes Agent 怎么把这颗大脑安全地放进真实世界：连接 **21 个聊天平台**（`gateway/`，483 个文件）、承受流式消息轰炸、支持单进程多租户隔离、7×24 定时自启动，并在 3,000+ 文件的高频迭代中靠 `boundary_lint` 与 `evals/` 不崩盘。

---

## 8.1 消息网关双重守卫：彻底根治 `/approve` 死锁

![消息网关核心：双重消息守卫与审批指令直通路径](assets/diagrams/18-gateway-double-guard.png)

想象一下一个所有聊天机器人开发者都会遇到的经典灾难场景：

1. 用户在 Telegram 里让 Agent 清理一个目录。
2. Agent 准备执行 `rm -rf ...`，触发安全审批门，发消息问用户：「请回复 `/approve` 确认执行」，然后**阻塞等待**。
3. 用户回复了 `/approve`。
4. 网关一看：「咦，这个会话正在忙（`_active_sessions`）！先把 `/approve` 塞进待处理队列等当前任务跑完再说吧！」
5. **死锁达成。** 任务永远等不到 `/approve`，`/approve` 永远等不到任务结束！

打开 `gateway/AGENTS.md`，Hermes 明确揭示了入站消息必经的 **两道顺序守卫（Two Sequential Guards）**：

1. **第一道守卫：Base Adapter（`gateway/platforms/base.py`）**
   当 `session_key in self._active_sessions` 时，把普通消息压入 `_pending_messages` 队列等待当前回合结束后消费。
2. **第二道守卫：Runner（`gateway/run.py` / `gateway/run_busy.py`）**
   通过声明式派发表 `_command_handler_table`（严禁写 `if canonical == ...` 链！），将命令明确划分为 `_IDLE_COMMANDS` 和 `_PLAIN_COMMANDS`（允许运行中执行），在消息触达 `running_agent.interrupt()` 之前拦截 `/stop`、`/new`、`/queue`、`/status`、`/approve`、`/deny`。

> **硬性架构规则**：任何必须在 Agent 阻塞等待期间生效的新控制/审批指令，**必须同时穿透这两道守卫并内联派发（inline dispatch）**——绝不允许丢给 `_process_message_background()` 去跟会话生命周期赛跑！

### 两个同样致命的网关陷阱

1. **隐私日志红线（`HX017`）**：因为运行日志会进入 `hermes debug share` 排障上传包，**`INFO` 及以上级别严禁打印任何用户正文、主题、昵称、邮箱或手机号**。只允许打印 `len(text)`、会话 ID、`hash_for_log(chat_id)` 或 `redact_phone(...)`；原文严格限制在 `DEBUG`。
2. **三套配置加载器的「幽灵差异」**：
   - `load_cli_config()`（CLI）：`load_config()` + `_CLI_DEFAULTS`
   - `load_config()`（`hermes tools/setup`）：用户配置深合并 `DEFAULT_CONFIG`
   - `load_user_config_effective()`（Gateway / TUI Gateway / Cron / Doctor）：用户文件 + managed overlay + `${VAR}` 展开，**不合并默认值**（用于对键是否存在敏感的读取方！）
   - *踩坑提示*：如果出现「CLI 里明明认这个配置项，Gateway 却完全没反应」，99% 是你在写读取逻辑时用错了 Loader 或忘了在 `DEFAULT_CONFIG` 注册！

---

## 8.2 流式交付四大契约：源自真实 Slack 重复消息事故

![流式交付四大契约：为什么聊天机器人的流式输出总是重复或冻结？](assets/diagrams/19-streaming-delivery-contract.png)

对于 Slack 原生流式输出（`chat.startStream` / `chat.appendStream` / `chat.stopStream`）这类 **`draft_stream_is_message = True`** 的适配器，核心特征是「**流本身就是最终消息**」。Hermes 团队在经历了真实的线上重复消息与流冻结事故（`NS-658` / `hermes#85796` / `gateway-gateway#210`）后，提炼出了 **4 条必须被变异测试守护的铁律**：

| # | 契约名称 | 违反后果 | 正确做法 |
| :--- | :--- | :--- | :--- |
| **1** | **草稿帧前缀稳定（Prefix-Stable）** | 整段快照被重复追加，形成「堆叠双胞胎消息」 | Frame N 必须是 Frame N+1 的严格字符串前缀！严禁每 tick 临时闭合代码块（`ensure_closed_code_fences`）、加闪烁光标后缀、在工具边界重置状态或实时转 `mrkdwn` |
| **2** | **终态由消费者宣告，Adapter 不猜测** | 触发 `delivered_final_matches` 不一致，补发一条重复终态消息 | `finish(final_text)` 一次性携带完整终态（含 verifier 页脚与完成说明）；流封口（seal）后绝不再改 `final_response` |
| **3** | **临时发送必带 `_interim_send = True`** | 进度播报或分段尾巴把实时流提前用半截文字封死 | 任何非回合终态的 `adapter.send()` 必须设 `metadata["_interim_send"] = True`；`send()` 与 `send_for_platform()` 两个出口门同时做封口拦截 |
| **4** | **对账优先 Edit，万不得已才 plain send** | 附带媒体的终态消息导致一屏两条几乎一样的回复 | 已封口的原生流本质上是普通消息（`chat.update` 可用）；先尝试 `edit_message(message_id)` 原地修正，仅在没有可编辑消息时退回 `send()` |

还有一个特别接地气的工程防坑：在检查适配器标志时必须写 **`draft_stream_is_message is True`**，而不能写 `if adapter.draft_stream_is_message:` —— 因为老单测里的 `MagicMock` 会把任意未定义的属性自动当成 truthy！

---

## 8.3 多 Profile 隔离、Cron 定时与配置安全接缝

![多 Profile 进程隔离与 Cron / 后台进程异步唤醒闭环](assets/diagrams/20-cron-profile-isolation.png)

### 一、`secret_scope.py`：Fail-Closed 的单进程多租户防火墙

当一个 Gateway / Cron / `serve` 进程同时托管多个 Profile（比如「个人工作」和「客户项目」）时，最大的安全梦魇是**静默的默认 Profile 凭据泄漏**。打开 [`agent/secret_scope.py`](https://github.com/NousResearch/hermes-agent/blob/04033c29c63/agent/secret_scope.py)（355 行），看它的 `get_secret()` 是如何做到 **Fail-Closed（失败关闭）** 的：

```python
# 来源：agent/secret_scope.py:245-276 (真实源码)
def get_secret(name: str, default: Optional[str] = None) -> Optional[str]:
    if profile_env.is_global_env(name):
        return _environ_or(name, default)
    bound = _bound_secrets()
    if bound is not None:
        val = bound.mapping.get(name)
        if val is not None:
            return val
        # 多路复用路由下未命中直接返回 default，绝不回落 os.environ 偷读别的租户的 Key！
        return default if serves_routed_profile() else _environ_or(name, default)
    if is_multiplex_active():
        launch_scope = _LAUNCH_BODY_SCOPE.get()
        if launch_scope is not None:
            return launch_scope().get(name, default)
        # 只要开了多路复用却忘了绑 Scope，立刻抛异常炸出 Bug，绝不默默放行！
        raise UnscopedSecretError(
            name,
            f"get_secret({name!r}) called with no profile secret scope active "
            f"while multiplexing is on. Reading os.environ here would risk leaking "
            f"another profile's value.",
        )
    return _environ_or(name, default)
```

配套还有三条配套纪律：
- **新建多租户宿主时必调 `set_multiplex_active(True)`**，否则上面所有防线都处于静默关闭状态！
- **跨线程**：必须用 `spawn_context_thread()`（复制 `contextvars`），禁用裸 `threading.Thread`。
- **跨进程**：必须用 `served_profile_child_env()` 清洗并注入目标 `.env`。

### 二、Cron 无人值守与后台长任务唤醒

- **Cron（`cron/`，71 个文件）**：基于 `croniter==6.2.4` 支持自然语言定时的日报/巡检/备份。关键隔离设计：**默认 `skip_memory=True` 且运行在独立会话**，防止凌晨 3 点的自动巡检把噪声塞进你白天聊天的记忆和上下文交替结构里。
- **后台进程通知（`run_notifications.py::arm_process_watcher`）**：执行 `terminal(background=true, notify_on_complete=true)` 后，Gateway 会挂一个 watcher；编译/测试跑完自动唤醒一轮新 Turn 汇报结果！支持 `heartbeat=N` 发送增量心跳。且所有注入必须取得明确的 **`admit_internal_event` 回执**（返回 `None` 不算成功），被拒时整批兄弟通知全部退回队列且**不消耗重试次数**。

### 三、配置文件的「单一写入接缝」与 `SystemExit` 坑

- **只写 `config.yaml` 用 `atomic_config_write` / `atomic_config_replace`**（底层 `ruamel.yaml` round-trip）：**完整保留用户手写注释**，且拒绝因遗漏字段造成的静默删键！任何直接调 `yaml.dump` / `yaml.safe_dump` 写配置的行为会被 CI 脚本 `scripts/check_config_yaml_writers.py` 拦截。
- **冷知识大坑**：读取配置的 `config_backend.py` 在不可用时会抛出 `ConfigBackendUnavailable`，**它继承自 `SystemExit` 而不是 `Exception`！** 所以守护进程、RPC 与 ticker 代码必须显式捕获它，普通的 `except Exception:` 根本拦不住！

---

## 8.4 插件生态边界守护与 Eval 评测工程体系

![插件生态边界守护与 Eval 评测工程体系](assets/diagrams/21-plugins-boundary-and-evals.png)

### 一、Core 与插件之间的单向防火墙（`scripts/boundary_lint.py`）

Hermes 的 `plugins/` 下有 **314 个 Python 文件、18 类子插件**（Model Providers 37 个、Platforms 21 个、Memory、Context Engine、Delegation、Browser、Computer Use、Web 等）。如果没有依赖边界约束，Core 很快就会到处 `from plugins.xxx import yyy`，彻底退化成大泥球。

`scripts/boundary_lint.py`（218 行）锁死两条红线：
1. **Core 绝不 import 任何具体的捆绑插件**（就连默认子代理策略也是以插件形式放在 `plugins/delegation/default/`，核心零特判！）。
2. **插件只能调用官方发布的 `hermes_cli/data/plugin_api.json` 与 `ctx` 对象**。
存量交叉被冻结在基线文件中，任何**新增越界**都会立刻让测试套件变红。

### 二、`evals/` 与反脆弱测试哲学

打开 `evals/`（**178 个文件、50 个子目录**），你会看到 Hermes 不是靠「肉眼聊两句觉得还行」来验收改动的，而是为每个高风险子系统都准备了真模型探针和 A/B 评测：
- `compaction`（压缩保真度）
- `child_cache_marker`（子代理缓存断点验证）
- `core_tool_deferral`（工具延迟加载）
- `delegation_grouping`（分批 `group` 交付）
- `anthropic_proxy_thinking_replay`（思考链回放兼容性）
- `approval_deny_dispatch`（审批拒绝穿透测试）
- `fanout_resource_bench`（扇出并发压测）

而在日常单元测试（`tests/AGENTS.md`）中，Hermes 明确禁止 **change-detector（变化探测器）测试**——不要去快照一段容易微调的提示词文案，而要去断言 **行为不变量**：
- 「每个已注册工具都属于至少一个 Toolset」
- 「没有工具的静态 Schema 描述点名了其他 Toolset 的工具」
- 「多轮交互中角色严格交替、System Prompt 字节不变」
- 用 **Hypothesis** 对状态机与边界输入做属性测试！
- OS 专属逻辑用 `@pytest.mark.platforms(...)` 跑在真实对应系统上，禁止伪造 `sys.platform`。

---

## 8.5 可抄作业清单

- [ ] 如果你要做聊天机器人 Agent，第一天就把 **控制/审批指令直通穿透** 和 **流式四契约（Prefix-Stable、消费者定终态、临时打标、Edit 优先）** 写进适配器测试。
- [ ] **日志脱敏**：INFO+ 日志绝不打用户正文与敏感信息，只打长度、ID 和哈希。
- [ ] 一旦准备支持多用户/多 Profile，立刻引入 **`ContextVar` + Fail-Closed `get_secret()`**，并用 `copy_context()` 包装所有子线程。
- [ ] 用 **`just check` / CI 脚本** 锁死工具发现、Core/插件边界和 Prompt 面积快照——机器比文档靠谱十倍。

---

# 第 9 章：巅峰横评（Hermes Agent v1.0.6 vs Pi v1.8.0）与 12 条黄金设计模式

> **本章一句话心智模型**：**底层原语惊人一致，产品目标塑造架构重心。** 读懂 Hermes 和 Pi 两位顶级开源 Harness 的共性与取舍，你就能在 10 分钟内为自己的 Agent 选对最省力的架构地基。

回到我们写这套教程的起点——参考文章拆解的 **Pi v1.8.0**（TypeScript Monorepo）与本教程拆解的 **Hermes Agent v1.0.6**（Python）。两者都是 2026 年最具工程代表性的开源 Agent Harness，把它们放在一张解剖台上对照，很多之前模糊的架构选择会瞬间变得无比通透。

---

## 9.1 全维度架构横评矩阵

![巅峰架构横评：Hermes Agent v1.0.6 vs Pi v1.8.0](assets/diagrams/22-hermes-vs-pi-comparison.png)

除了图 22 的总表之外，我们再从 **「做产品时的真实选型痛点」** 深入拆解 5 个最关键的差异点：

### 差异 1：会话历史的本质 —— 「FTS5 关系库」vs「JSONL 树形日志」

- **Pi（`pi-coding-agent`）** 选择了类似 Git 的 **Append-only JSONL 树形会话**（`id` + `parentId` + `leaf` 指针）。它的强项是**极致的轻量与分支回溯体验**——开发者调试代码时随时 `/tree` 分叉试另一条修复路线，零数据库迁移负担，且分支摘要作为普通记录追加在日志里。
- **Hermes Agent** 选择了 **SQLite WAL（Schema v35）+ FTS5 全文检索**（配合谱系标记 `_branched_from` / `_delegate_from` / `_reset_from`）。它的强项是**跨会话回忆、多端并发读写、结构化统计（Token/Cost/回执）与 `system_prompts` 哈希去重**——当你每天在 Telegram、桌面端和 CLI 上累计跑了几百个会话后，能秒级 `session_search("上次怎么配 nginx SSL")` 的体验无可替代。

**怎么选？**
- 纯本地单人 Coding CLI → Pi 的 **JSONL 树** 极其优雅、人类可读可 diff。
- 多端常驻、多租户、需要跨会话长期回忆 → Hermes 的 **SQLite WAL + FTS5** 是唯一靠谱解。

### 差异 2：沙箱代码执行 —— 「QuickJS/WASM」vs「Python Kernel RPC」

- **Pi（`pi-codemode`）** 用 QuickJS / WASM 沙箱运行 JS 多工具编排脚本，**强隔离、启动极快、天然跨平台、宿主机逐个校验工具权限**。
- **Hermes（`execute_code`）** 用持久 Python Kernel（支持本地和远端）通过 RPC 编排工具，**天然契合数据分析/ML/科研/复杂脚本生态**，并配有 `parent::child::id` 的 LRU 保护生命周期。

**怎么选？**
- 面向不可信多租户或嵌入前端/Node 宿主 → 抄 Pi 的 **QuickJS/WASM 沙箱**。
- 面向开发者工作台、数据工程、自动化运维或已有 Docker/Modal 沙箱 → 抄 Hermes 的 **Python Kernel RPC**。

### 差异 3：自进化与长期记忆 —— Hermes 的绝对护城河

- **Pi** 更像一台纯粹的「精密发动机 + 赛车底盘」，上下文资源、规则文件、扩展钩子留给使用者按需组装，内核不强加自学习闭环。
- **Hermes** 把 **「用得越久越懂你」** 直接做成了原生一等公民：`MEMORY.md` / `USER.md` + `SKILL.md`（符合 `agentskills.io`）+ `.usage.json` + `Curator` 自动归档与回滚快照。

### 差异 4：可靠性路线 —— 「单主干强自愈」vs「双主线 Durable Harness」

- **Pi v1.8.0** 特意建了**第二条独立主线** `pi-durable` + `chord` + `pi-env`：串行 mutation line、group-commit、1 秒延迟流式进度、意图先于副作用日志（ToolTask replay policy），专门攻克「进程被杀掉后如何从第 10 步精准断点续跑」。
- **Hermes v1.0.6** 聚焦单主干极致的**运行期韧性**：43 个 `turn_*.py` 阶段（压缩自愈 + 重试冷却 + 重复熔断 + 宽限轮）+ `worker_executions`/`worker_receipts` 回执 + `cron` 持久化调度 + 7 种持久远程沙箱（Modal/Daytona 支持休眠唤醒）。

### 差异 5：评测体系 —— 「Docker A/B 文档增益」vs「50 子目录真模型探针矩阵」

- **Pi（`packages/evals`）** 在方法论上极其漂亮：用 Docker 容器隔离 + 随机顺序 A/B `Documentation-lift` 实验 + `Blocked Pair` 防偏差护栏 + `score === 1` 严格通过率。
- **Hermes（`evals/`）** 在广度上极其惊人：50 个子目录覆盖缓存断点、思考链回放、MCP OAuth、审批穿透、分批委派、并发扇出压测，并辅以 `boundary_lint` / `prompt_surface` / `check_tool_discovery` 静态 CI 防线。

---

## 9.2 从零打造你自己的 Agent：12 条黄金设计模式

无论你要做的是 **个人 Code Agent**、**垂直领域通用 Agent**，还是 **企业级多端助理**，把下面 12 条从 Hermes 与 Pi 共同提炼出来的黄金模式当成上线前检查表，就能避开 90% 的返工：

| # | 设计模式 | 核心做法 | 来源标杆 |
| :--- | :--- | :--- | :--- |
| **1** | **窄腰核心 + L2 优先** | 默认只给 5~8 个高内聚原语工具；90% 新能力用 CLI + `SKILL.md` 交付 | Hermes |
| **2** | **Byte-Stable 前缀锁** | System Prompt 启动后一字节不改，附 SHA-256 断言；动态内容走 `user`/`tool` 旁路 | Hermes |
| **3** | **声明式 ProviderProfile** | 协议差异收敛为插件 + `OMIT_TEMPERATURE` 哨兵 + `StreamFn` 依赖注入 | Hermes + Pi |
| **4** | **主/辅双模型路由** | 压缩、标题、摘要、审阅全走廉价辅模型，钩子事件与主循环严格隔离 | Hermes |
| **5** | **分阶段状态机循环** | 用统一 `action` 返回协议拆分 Loop；标配宽限轮、重复熔断与压缩超时硬刹车 | Hermes |
| **6** | **合法 `/steer` 与 Append-Only** | 用户中途纠偏攒到工具返回后作为独立 `user` 行注入，绝不篡改已落盘 `tool` 行 | Hermes + Pi |
| **7** | **四级上下文压缩漏斗** | 免费剪旧工具 → 不拆 `tool_call/tool` 切分 → 辅模型摘要 → 确定性回退 | Hermes |
| **8** | **双轨工具分发 + 动态重写** | 状态工具走 Inline 表，外部工具走 Registry；运行时按启用集合注入跨工具提示 | Hermes |
| **9** | **代码编排折叠 RPC** | 提供 `execute_code` / WASM 沙箱，把多步检索过滤留在内存，只回最终结论 | Hermes + Pi |
| **10** | **隔离上下文子代理** | 默认 `leaf` 剥离递归与写记忆工具；保留失败原文不丢弃成果 | Hermes |
| **11** | **网关双守卫 + 流式四契约** | 审批/控制指令穿透排队；流式输出严格前缀稳定、消费者定终态、Edit 优先对账 | Hermes |
| **12** | **Fail-Closed 隔离 + 契约测试** | 多租户未绑 Scope 立即抛错；测行为不变量而非脆弱文案快照；加 `boundary_lint` | Hermes + Pi |

> **最实用的一句选型忠告**：不要一上来就照抄 Hermes 的全部 3,000 个文件，也不要造一个连压缩和错误边界都没有的 30 行玩具。**最完美的起点，就是第 10 章我们为你准备好的 8 模块、纯标准库、自带 11 项契约测试的 `Mini-Hermes`！**

---

# 第 10 章：从零手搓 `Mini-Hermes` 完整实战指南

> **本章一句话心智模型**：**读懂 100 篇架构解析，不如亲手跑通一套 8 模块、零第三方依赖、自带 11 项契约测试的 Agent 骨架。** 把它跑通的那一刻，你才真正拥有了「随时造一个自己的 Code Agent 或通用 Agent」的自由。

![从零手搓 Mini-Hermes 实战蓝图（8 模块全解析）](assets/diagrams/23-mini-hermes-blueprint.png)

---

## 10.1 马上跑起来：30 秒验证双模式端到端运行

我们已经在教程目录的 [`mini_hermes/`](https://github.com/lihan0421/hermes-agent-tutorial/tree/main/mini_hermes/) 中实现了一套 **纯 Python 3.11+ 标准库（零第三方必装依赖）** 的教学级完整框架，并且内置了无需 API Key 即可确定性运行的 **`--demo code`** 与 **`--demo general`** 两大实战剧本！

打开终端，进入 `hermes-agent-tutorial/` 目录，直接运行下面三条命令：

```bash
git clone https://github.com/lihan0421/hermes-agent-tutorial.git
cd hermes-agent-tutorial

# 1. 运行全部 11 项行为契约测试（验证缓存锁定、压缩、FTS5、子代理隔离、宽限轮等）
python3 -m unittest discover -s tests -v

# 2. 零 API Key 体验完整 Code Agent 剧本（搜索 -> 读代码 -> 复现失败测试 -> 精准 Patch -> 复测通过 -> 沉淀 SKILL.md）
python3 -m mini_hermes.cli --demo code

# 3. 零 API Key 体验完整通用 Agent 剧本（写 USER.md -> FTS5 跨会话检索 -> 派发隔离 leaf 子代理 -> 写 MEMORY.md）
python3 -m mini_hermes.cli --demo general
```

下面是从本机**真实执行**捕获的运行输出（非虚构示例！）：

```text
Ran 11 tests in 0.121s
OK

=== Mini-Hermes Demo: CODE ===
Session: sess_cd33413fea14 | Iterations: 7 | Cache Intact: True
System SHA-256: ccd8da67ac7477a1…
Tokens: prompt=9750, cached=7519, completion=268

--- Tool Trajectory ---
  [Iter 1] search_files -> {"pattern": "apply_discount", "hits": [{"path": "pricing.py", ...}]}
  [Iter 2] read_file    -> {"path": "pricing.py", "start_line": 1, "end_line": 3, ...}
  [Iter 3] run_terminal -> {"exit_code": 1, "stderr": "... FAIL ..."}
  [Iter 4] patch_file   -> {"status": "patched", "path": "pricing.py", "delta_chars": 44}
  [Iter 5] run_terminal -> {"exit_code": 0, "stderr": "... ok ..."}
  [Iter 6] skill_manage -> {"status": "created", "name": "fix-pricing-discount", ...}

=== Mini-Hermes Demo: GENERAL ===
Session: sess_a0fefc0e8285 | Iterations: 5 | Cache Intact: True
System SHA-256: ad5e7c3f2920b66f…
Tokens: prompt=4624, cached=3162, completion=188

--- Tool Trajectory ---
  [Iter 1] memory_manage  -> {"status": "appended", "target": "user", ...}
  [Iter 2] session_search -> {"query": "Prompt Cache", "results": [{"session_id": "sess_69d9763870ab", ...}]}
  [Iter 3] delegate_task  -> {"child_session_id": "sess_ac45eb3e1135", "mode": "leaf_general", "iterations": 2, ...}
  [Iter 4] memory_manage  -> {"status": "appended", "target": "memory", ...}
```

### 接上你的真实大模型立刻开聊

只要你有任意 OpenAI 兼容接口（OpenAI / DeepSeek / OpenRouter / Qwen DashScope / 本地 Ollama / vLLM / LM Studio），不需要装任何 SDK，直接一行命令启动交互式 REPL：

```bash
# 例 1：接入 DeepSeek 做 Code Agent
export DEEPSEEK_API_KEY="sk-your-key"
python3 -m mini_hermes.cli \
  --mode code \
  --base-url "https://api.deepseek.com/v1" \
  --model "deepseek-chat" \
  --api-key-env DEEPSEEK_API_KEY

# 例 2：接入本地 Ollama 做通用 Agent（主辅模型分离）
python3 -m mini_hermes.cli \
  --mode general \
  --base-url "http://localhost:11434/v1" \
  --model "qwen3:14b" \
  --aux-model "qwen3:4b"
```

REPL 内置的斜杠指令：`/mode code|general|full`、`/compress`、`/skills`、`/memory`、`/search <关键词>`、`/steer <纠偏消息>`、`/stats`、`/help`、`/quit`。

---

## 10.2 八大模块逐个精讲：真实源码如何呼应前 9 章？

下面这张映射表把 `mini_hermes/` 的 8 个文件与原版 Hermes Agent v1.0.6 一一对应：

| `mini_hermes/` 模块 | 对应原版 Hermes 模块 | 浓缩保留的核心不变量 |
| :--- | :--- | :--- |
| [`__init__.py`](https://github.com/lihan0421/hermes-agent-tutorial/blob/main/mini_hermes/__init__.py) | `run_agent.py` 导出 | 清晰公开 API 表面 |
| [`providers.py`](https://github.com/lihan0421/hermes-agent-tutorial/blob/main/mini_hermes/providers.py) | `providers/base.py` + `auxiliary_client.py` | `ProviderProfile`、`OMIT_TEMPERATURE`、`OpenAICompatTransport` 指数退避、`AuxiliaryRouter` |
| [`storage.py`](https://github.com/lihan0421/hermes-agent-tutorial/blob/main/mini_hermes/storage.py) | `persistence/sqlite/_schema_ddl.py` | SQLite WAL、`system_prompts` 哈希去重、`messages_fts` FTS5 触发器同步 + BM25 排序 |
| [`memory_skills.py`](https://github.com/lihan0421/hermes-agent-tutorial/blob/main/mini_hermes/memory_skills.py) | `agent/memory_manager.py` + `skills/` | `MEMORY.md`/`USER.md` 安全扫描、`SKILL.md` Frontmatter、≤60 字索引、**全文读取严禁分页**、`.usage.json` |
| [`tools.py`](https://github.com/lihan0421/hermes-agent-tutorial/blob/main/mini_hermes/tools.py) | `tools/registry.py` + `schemas.py` + `process_registry_termination.py` | 声明式注册、`TOOLSETS` 双模式、动态 Schema 跨工具提示、2048 字符错误截断、单匹配 `patch_file`、进程组先 `SIGTERM` 再 `SIGKILL` |
| [`context.py`](https://github.com/lihan0421/hermes-agent-tutorial/blob/main/mini_hermes/context.py) | `agent/prompt_builder.py` + `prompt_caching.py` + `conversation_compression.py` | 字节锁定 SHA-256 指纹 + 两阶段压缩（先零 LLM 剪旧工具，再安全切分 + 辅模型摘要 + 确定性回退） |
| [`agent.py`](https://github.com/lihan0421/hermes-agent-tutorial/blob/main/mini_hermes/agent.py) | `agent/conversation_loop.py` + `inline_tool_executors.py` + `subagents/` | 分阶段 Turn Loop、严格角色交替断言、`/steer` 合法落位、重复熔断、宽限轮、隔离 `leaf` 子代理 |
| [`cli.py`](https://github.com/lihan0421/hermes-agent-tutorial/blob/main/mini_hermes/cli.py) | `cli.py` | 薄外壳 REPL + `--demo code` / `--demo general` 双剧本 |

### 核心精讲 1：`providers.py` —— 零依赖 HTTP 协议层与主辅分流

`OpenAICompatTransport` 只使用 Python 标准库 `urllib.request`，却完整实现了生产级所需的超时控制、429/5xx 指数退避重试、`OMIT_TEMPERATURE` 哨兵跳过温度字段、以及 `cached_tokens` 用量提取：

```python
# 摘自 mini_hermes/providers.py
if self.profile.temperature is not OMIT_TEMPERATURE and self.profile.temperature is not None:
    payload["temperature"] = self.profile.temperature
...
if exc.code in (429, 500, 502, 503, 504) and attempt + 1 < self.max_retries:
    time.sleep(0.5 * (2**attempt))
    continue
```

而 `AuxiliaryRouter` 把摘要请求定向到 `profile.effective_aux_model()`，并显式标记 `purpose="aux_compression"`，彻底与主推理调用解耦。

### 核心精讲 2：`context.py` —— 安全切分点校验（绝不拆散 `tool_call/tool`）

压缩器里最致命的一行逻辑就是 `_is_safe_split_index()` —— 只要它守住了，你的 Agent 永远不会在压缩后收到「orphan tool message」的 HTTP 400：

```python
# 摘自 mini_hermes/context.py
@staticmethod
def _is_safe_split_index(messages: list[dict[str, Any]], idx: int) -> bool:
    """绝不直接切开 assistant(tool_calls) -> tool 原子事务！"""
    if idx <= 1 or idx >= len(messages):
        return False
    if messages[idx].get("role") == "tool":
        return False
    prev = messages[idx - 1]
    if prev.get("role") == "assistant" and prev.get("tool_calls"):
        return False
    return True
```

而且在触发摘要前，Stage 1 优先把历史早期冗长的 `tool` 返回体替换成紧凑占位符——单测 `test_two_stage_compression_prunes_tools_before_llm` 专门验证了：**当免费裁剪已经能把 Token 压回预算内时，`aux_router.call_count` 必须严格等于 `0`！**

### 核心精讲 3：`tools.py` —— 动态 Schema 重写 + 安全工作区边界

为了让 `Mini-Hermes` 既能安全改代码，又不会产生跨工具幻觉，我们在 `ToolEntry.to_openai_schema()` 中复刻了 Hermes 的动态重写思想：

```python
# 摘自 mini_hermes/tools.py
def to_openai_schema(self, active_names: set[str]) -> dict[str, Any]:
    desc = self.description
    # 只有目标工具确实在当前活跃集合里时，才动态补上跨工具协同提示！
    if self.name == "search_files" and "read_file" in active_names:
        desc += " Follow up with `read_file` to inspect specific line ranges."
    if self.name == "patch_file" and "run_terminal" in active_names:
        desc += " Verify edits afterwards with `run_terminal` tests."
    ...
```

并且所有文件操作都强制通过 `ctx.resolve_safe_path()` 校验绝对路径，防止模型通过 `../../etc/passwd` 逃逸出工作区；`patch_file` 强制要求 `original.count(target) == 1`，避免模糊错改！

### 核心精讲 4：`agent.py` —— 每一轮都运行的不变量守护

打开 `MiniHermesAgent.run_turn()`，你会看到我们把 Hermes 最核心的三条运行时守护直接变成了**每轮必检的硬约束**：

1. **缓存指纹自检**：`if not self._verify_cache_prefix(): cache_intact = False` —— 任何意外篡改 `messages[0]` 都会立刻亮红灯！
2. **严格角色交替校验**：`validate_role_alternation(self.messages)` —— 杜绝 `user → user` 和孤儿 `tool`！
3. **预算耗尽宽限轮**：`while iterations < self.config.max_iterations or budget_grace_pending:` —— 最后一轮自动置 `active_tools = None` 并追加系统收尾提示，优雅交付总结！

同时，`run_turn()` 中展示了 **`/steer` 的合法落位**：在本轮所有 `tool` 消息追加完毕后，再把 `_steer_queue` 里的纠偏指令以独立 `user` 行入队；`delegate_task` 则创建全新的 `MiniHermesAgent` 子实例（`leaf_code` / `leaf_general`），强制剥离 `delegate_task` 与 `memory_manage`，并把 `parent_session_id` 记入同一份 SQLite 谱系库中。

---

## 10.3 11 项行为契约测试：像 Hermes 核心团队一样写测试

打开 [`tests/test_mini_hermes.py`](https://github.com/lihan0421/hermes-agent-tutorial/blob/main/tests/test_mini_hermes.py)，你会发现没有一个测试去死板地匹配「某段英文提示词是不是一字不差」，而是全部验证 **真正的行为契约**：

1. `test_prompt_cache_prefix_byte_stability` —— 即使中途写入新记忆，本会话全程发给模型的 System Prompt 必须完全一致。
2. `test_role_alternation_and_steer_injection` —— `/steer` 必须落在 `tool` 之后、序列严格合法为 `system → user → assistant → tool → user → assistant`。
3. `test_two_stage_compression_prunes_tools_before_llm` —— 免费裁剪够用时，绝不花钱调辅模型。
4. `test_two_stage_compression_never_splits_tool_pairs` —— 触发 LLM 摘要后，输出序列依然满足 `validate_role_alternation`。
5. `test_sqlite_fts5_session_search` —— `system_prompts` 自动去重为 1 行，FTS5 精确命中跨会话记录。
6. `test_memory_and_skill_closed_loop` —— 安全扫描拦截注入文本、`SKILL.md` 全文读取不截断、`.usage.json` 准确计数。
7. `test_code_agent_e2e_patch_and_verify` —— 端到端真改文件、真跑 `unittest` 通过并沉淀 `fix-pricing-discount` 技能。
8. `test_subagent_isolation_and_leaf_restrictions` —— 子代理独立 `session_id` 且绝不包含 `delegate_task` / `memory_manage`。
9. `test_iteration_budget_grace_call` —— 预算耗尽后触发恰好 1 次无工具的宽限收尾轮。
10. `test_tool_error_truncation_bound` —— 10KB 报错体被安全截断在 2,100 字符内。
11. `test_toolset_mode_switching_code_vs_general` —— `code` 与 `general` 模式工具集互斥清晰，且动态 Schema 提示准确生效。

---

## 10.4 进阶改造路线：如何把 `Mini-Hermes` 变成你的专属王牌 Agent？

拿到这个跑得通、测得全的骨架后，按你的目标方向逐个叠加「高杠杆模块」即可：

### 路线 A：打造成强力 **Code Agent**（对标 Claude Code / Codex / Pi）
1. **接入流式输出（SSE）**：在 `OpenAICompatTransport` 里把 `stream=True` 解析出来，实时把增量文本推给终端或 IDE。
2. **加 `execute_code` 工具**：起一个受限 Python 子进程或 QuickJS WASM 沙箱，通过 JSON-RPC/stdin-stdout 暴露 `tools.*` 回调，瞬间获得 Hermes 同款「零上下文膨胀」能力。
3. **升级 `patch_file` 为 V4A Diff + 模糊匹配**：直接参考 Hermes 的 [`tools/builtin/files/v4a.py`](https://github.com/NousResearch/hermes-agent/blob/04033c29c63/tools/builtin/files/v4a.py) 和 `fuzzy.py`。
4. **加 Git Worktree 并发沙箱与 LSP 诊断**：每个任务开独立 worktree，改完代码自动跑 `ruff` / `tsc` / `pytest` 反馈给下一轮。

### 路线 B：打造成 **个人全能通用 Agent**（对标 Hermes Desktop / 飞书&Telegram 助理）
1. **套上薄网关外壳**：接入 Telegram Bot API 或飞书长连接，第一天就把第 8 章的 **双重守卫**（`/stop`、`/approve` 穿透排队）和 **流式四契约** 实现进去。
2. **加 `CronScheduler`**：每小时/每天用独立会话 + `skip_memory=True` 跑晨间简报、竞品监控或仓库巡检。
3. **加 `Curator` 后台任务**：每隔 24 小时扫一遍 `.usage.json`，把 30 天没用过的自建技能移入 `skills/.archive/` 并打 `tar.gz` 快照。
4. **接入多端网页/MCP**：给常用 SaaS 工具（Notion/Calendar/GitHub）挂上 MCP 客户端，按 Profile 分桶记录信任状态。

### 路线 C：打造成 **团队级可靠执行平台**
1. 引入 **Fail-Closed `SecretScope`**（第 8.3 节），确保单进程多租户零串密。
2. 引入 Pi Durable 的 **意图先于副作用日志**（`ToolTask` replay policy），支持进程崩溃后从断点续跑。
3. 构建 **Eval 回归集**：把每次线上修好的经典 Case 固化成自动化 E2E 测例，换模型或改 Prompt 时一键 A/B 验收！

---

## 结语

回看整条旅程：从第 1 章的沙漏窄腰全景，到第 2 章的 `ProviderProfile`、第 3 章的 43 阶段 Turn Loop、第 4 章的 KV-Cache 与两阶段压缩、第 5 章的工具双轨与 `execute_code` RPC、第 6 章的 FTS5 + `SKILL.md` 闭环、第 7 章的子代理编排、第 8 章的网关双守卫与流式契约，再到第 9 章的 Hermes vs Pi 横评与第 10 章亲手跑通 `Mini-Hermes`。

现在你已经不只是「读懂了一个 Agent」，而是手里握着一张**经过顶级开源工程验证的建筑蓝图 + 一套能跑的钢结构地基**。打开你的编辑器，改掉 `mini_hermes/` 的第一行工具定义，去造属于你自己的 Agent 吧！
