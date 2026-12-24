# 前言：为什么要亲手拆解 OpenAI Codex CLI（Rust）？

![OpenAI Codex CLI (Rust) 架构设计深度拆解封面](../assets/diagrams/00-cover.png)

如果只给你一句评价，我会这么总结 **OpenAI Codex CLI（`codex-rs`）**：

> **它不是一个“调了大模型 API 的命令行脚本”，而是一座用 Rust 筑起来的工业级编码代理堡垒——核心状态机、协议契约、原子补丁引擎、三大操作系统原生沙箱、AI 安全审查官与统一多端服务协议，每一层都用编译器和操作系统内核把风险锁死。**

很多人初学 Coding Agent 时，容易陷入一个误区：写一个 `while True` 循环，把用户的需求发给模型，拿到工具调用就用 `subprocess.run(cmd, shell=True)` 直接跑，拿到文件修改就用 `open(path, "w").write(...)` 一把覆写。演示 Demo 时它确实惊艳无比，但只要把它放进真实仓库跑上 10 分钟，各种噩梦就会接踵而至：

- **UI 和引擎焊死在一起**：模型流式输出到一半，用户想按 `Esc` 打断，整个终端直接卡死。
- **大模型算错行号**：传统 `unified diff` 的 `@@ -42,7 +42,9 @@` 动不动错位一行，文件改得面目全非。
- **一次误操作酿成事故**：在提示词里写了一百遍“千万别删我的重要目录”，结果模型遇到诡异的环境变量拼接，或者读取了带 Prompt Injection 的网页，转身就执行了高危命令。
- **提权防不胜防**：哪怕你限制了“只准写当前项目目录”，只要没锁住 `.git/hooks/pre-commit`，模型就能种下一段脚本，等你下次亲自敲 `git commit` 时借尸还魂。
- **每加一个端就重写一遍**：终端 CLI 一套代码，IDE 插件又一套代码，桌面 App 再一套代码，行为和权限策略天天漂移。

**`openai/codex`（本文所有源码锚点均基于验证快照 [`968b740`](https://github.com/openai/codex/tree/968b740)）把这些问题几乎全部正面硬刚了一遍。**

在最新的 `codex-rs` Cargo Workspace 中，我们能看到 **177 个 Workspace Member Crate**、**6,727 个 `.rs` 源文件**（其中 **3,959 个非测试源文件**）、**17 个 `ext/` 扩展 crate** 和 **31 个 `utils/` 基础复用库**，全部统一使用 **Rust Edition 2024** 与 **Apache-2.0** 协议。

## 这本教程怎么带你读懂它？

你完全不需要先成为 Rust 大神，也不需要把 177 个 Crate 挨个背下来。整套教程按 **“先全景 → 再主干 → 后防线 → 再扩展 → 最后亲手造一个”** 的路线组织成 10 章，并配有 **18 张 2x Retina 架构图**：

| 章节 | 核心主题 | 配图 | 你能带走的硬核设计 |
| --- | --- | --- | --- |
| 第 1 章 | 全景分层与 12 步任务泳道 | 01、02 | 看懂 177 个 Crate 如何切出清晰的 5 层边界 |
| 第 2 章 | SQ / EQ 异步双队列与 Core 循环 | 03 | 有界背压、唯一关联 ID、随时打断不串台 |
| 第 3 章 | Responses API 与上下文分片 | 04 | `WorldState` 前缀稳定与 Prompt Cache 保鲜 |
| 第 4 章 | `apply-patch` V4A 原子补丁引擎 | 05 | 为什么抛弃行号 + 4 级模糊匹配 + 事务回滚 |
| 第 5 章 | 三大原生 OS 沙箱与 ExecPolicy | 06、07 | Seatbelt / bwrap+seccomp / ACL + Starlark 规则 |
| 第 6 章 | Code Mode 与 Guardian 安全评审 | 08、09 | 进程隔离 V8 运行时 + 独立“审稿模型” |
| 第 7 章 | App-Server 协议与多智能体协作 | 10、11 | 一核驱动全端 + 拓扑图 + 共享留言板 |
| 第 8 章 | 扩展体系、Rollout 与配置安全 | 12、13 | 14 个 Hooks、Memories、JSONL 倒序扫、Keyring |
| 第 9 章 | Codex vs Hermes vs Pi 横评与模式 | 14、15 | 三种语言的架构取舍 + 10 个可直接照抄的模式 |
| 第 10 章 | 从 0 手搓零依赖 Mini-Codex | 16、17 | 7 个纯标准库 Python 模块 + 14 项全绿契约测试 |

## 源码验证声明

本教程中出现的每一个 Crate 数量、结构体名称、枚举变体、常量值与注释细节，均直接核验自公开仓库 [`openai/codex`](https://github.com/openai/codex/tree/968b740)（提交 `968b740`，2026-12-24）。所有外部链接均为可访问的公开 HTTPS 地址。此外，本目录自带一个 **零第三方依赖、无需 API Key 即可跑通完整 `--demo` 演示** 的 `mini_codex/` Python 实现，帮助你把抽象的 Rust 设计真正变成手里能敲、能测、能改的代码。

让我们直接掀开引擎盖，从第 1 章的 177 个 Crate 全景图开始！

## 核心术语速查表（新手读前 1 分钟扫一眼）

| 术语 | 大白话解释 | 对应 `codex-rs` 位置 |
| --- | --- | --- |
| **SQ / EQ** | 提交队列（发指令）与事件队列（收结果），让界面和内核彻底解耦 | `core/src/session/`、`protocol` |
| **V4A Patch** | 不靠易错行号、改用语义锚点和上下文定位的补丁格式 | `apply-patch/` |
| **Seatbelt / bwrap / ACL** | 分别对应苹果、Linux 和 Windows 的操作系统原生隔离笼子 | `sandboxing/`、`linux-sandbox/`、`windows-sandbox-rs/` |
| **ExecPolicy** | 把“哪些命令直接跑、哪些弹窗问、哪些直接封死”写成可审计规则 | `execpolicy/`、`execpolicy-rules/` |
| **Guardian** | 独立于干活模型的“安全审查官”，专门抓语义绕过与密钥外传 | `guardian-context/`、`ext/guardian-*` |
| **Code Mode** | 让模型写一段受控脚本一次性编排多个工具，省掉多轮往返延迟 | `code-mode*` |
| **App-Server** | 统一后端服务进程，用同一套强类型协议同时驱动终端、IDE 和桌面端 | `app-server*` |
| **Rollout** | 只追加不覆盖的会话流水账（JSONL），崩溃不丢历史、随时能回放 | `rollout/` |
| **Prompt Cache** | 大模型把开头一模一样的字节缓存起来复用，省钱又提速 | `core/src/client.rs`、`context-fragments/` |
| **Hook / Skill / Memory** | 分别负责“关键节点插针”“标准操作手册”和“跨会话记住偏好” | `hooks/`、`skills/`、`ext/memories/` |

祝你阅读愉快，现在就从第 1 章的全景架构出发，一步步把工业级编码代理的每一块核心拼图亲手装进自己的工具箱吧。
