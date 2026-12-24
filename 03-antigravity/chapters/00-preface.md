# 序言：为什么 Google Antigravity 值得每个做 Agent 的工程师深挖一次

![一文读懂 Google Antigravity 架构设计封面](../assets/diagrams/00-cover.png)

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
