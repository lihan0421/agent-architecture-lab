# 第 1 章：codex-rs 全景分层与一次真实任务的 12 步泳道

> **一句话心智模型**：`codex-rs` 用 177 个小型专职 Crate 筑起“契约 → 核心 → 沙箱执行 → 隔离运行时 → 扩展持久化”五层堡垒，让 UI 永远只负责发意图和画事件，副作用永远被关在最底层笼子里。

![codex-rs 工作区全景与分层架构图](../assets/diagrams/01-codex-rust-workspace.png)

## 一、先打个比方：为什么大餐厅不会让服务员进后厨炒菜？

想象一家一天要翻台一千次的高档餐厅。如果只有一个全能老板既在门口迎宾、又去点菜、又亲自颠勺、还顺手洗碗和算账，那么只要有一桌客人突然想改单，整家餐厅都会瞬间瘫痪，甚至把生肉和熟菜混在同一个盘子里。

工业级餐厅一定会拆出清晰的分工：

- **前厅接待（L1 接入层）**：服务员、外卖平台和小程序都只负责把点菜单规范化递给传菜口。
- **主厨调度台（L2 核心层）**：总厨盯着传菜口，拆解先做哪道、哪道需要客人确认口味，自己不亲自搬煤气罐。
- **带防火墙的操作间（L3 执行与沙箱层）**：真正碰明火（跑 shell 命令）和动菜刀（改代码文件）的地方，装有自动灭火器和权限门禁。
- **特需加工与食安质检（L4 Code Mode 与 Guardian 层）**：特殊批量加工放在独立隔间（V8 Isolate），端上桌前由独立食安员（Guardian）抽检一次。
- **仓库、冷链与加盟插件（L5 多智能体、扩展与持久化层）**：菜谱库（Skills）、老顾客档案（Memories）、流水账（Rollout）和外包供应链（MCP）全部插拔式接入。

在 [`codex-rs/Cargo.toml`](https://github.com/openai/codex/blob/968b740/codex-rs/Cargo.toml) 里，这种分工被切成了 **177 个 Workspace Member Crate**，涵盖 **6,727 个 `.rs` 文件**（3,959 个非测试源文件）。乍一看数量惊人，但一旦放进下面这张 5 层地图，你立刻就能认清每个核心 Crate 的门牌号：

| 层级 | 代表 Crate | 核心职责（大白话） |
| --- | --- | --- |
| **L1 接入与前端层** | `cli`、`arg0`、`tui`、`app-server`、`app-server-protocol`、`app-server-daemon` | 所有人和客户端的入口；统一把交互翻译成结构化请求与事件 |
| **L2 核心引擎与协议层** | `core`、`protocol`、`context-fragments`、`models-manager`、`codex-api` | 会话状态机、SQ/EQ 双队列、上下文分片组装、Responses API 通信 |
| **L3 执行、补丁与沙箱层** | `apply-patch`、`execpolicy`、`execpolicy-rules`、`sandboxing`、`linux-sandbox`、`bwrap`、`windows-sandbox-rs`、`mxc-sandbox` | 把模型意图变成受控的磁盘修改与内核隔离命令 |
| **L4 代码模式与安全评审层** | `code-mode`、`code-mode-host`、`code-mode-protocol`、`code-mode-runtime`、`guardian-context` | 独立 V8 脚本运行时 + 独立上下文的安全审查底座 |
| **L5 多智能体、扩展与存储层** | `agent-graph-store`、`agent-roles`、`message-board`、17 个 `ext/*`、`hooks`、`skills`、`rollout`、`config-schema`、`keyring-store` | 可插拔业务能力、会话拓扑、JSONL 流水持久化与系统钥匙串 |

## 二、一次真实编码任务的 12 步端到端泳道

光看静态目录很容易困，我们直接跟拍一次真实任务：**用户敲下“修复解析越界并跑单测”，到屏幕上弹出绿灯通过**，到底穿过了哪些模块？

![一次真实编码任务的 12 步端到端泳道图](../assets/diagrams/02-codex-e2e-swimlane.png)

把 12 步拆成慢动作，你会发现三个非常反直觉但极其聪明的工程细节：

1. **第 01–03 步：TUI 不直接调用 `core` 的函数，而是先入队。**
   用户在终端按回车后，请求被封装成携带环境权限信息的 `TurnInput`，写入容量为 `512` 的有界提交队列（SQ），并分配一个唯一 `id`。这意味着即便核心正在忙着跑上一个命令，UI 依然丝滑不卡顿。
2. **第 04–07 步：上下文组装、Hook 触发与流式落盘并行协作。**
   `codex-core` 取出提交后，先触发 `UserPromptSubmit` 生命周期 Hook，同时把稳定系统前缀、`WorldState` 增量快照和工具 Schema 拼装好，并把用户消息旁路追加到 JSONL Rollout。Responses API 返回的文本与推理增量（Delta）会立刻通过事件队列（EQ）推回 TUI 逐字渲染。
3. **第 08–12 步：每一个副作用都必须连过“三道安检门”。**
   模型提出 `apply_patch` 或 `cargo test` 后，并不会马上落地执行，而是先经过 **`execpolicy` 静态规则 + `Guardian` 语义安全评审 + OS 沙箱边界检查**。需要人类拍板时，Turn 会原地挂起等待 `ReviewDecision` 通过 `Answer` 消息回传；执行完毕后再把结果送回模型收口，同时将最终状态写入 Rollout 并同步 SQLite 会话索引。

## 三、真实源码锚点：Workspace 配置长什么样？

打开 [`codex-rs/Cargo.toml`](https://github.com/openai/codex/blob/968b740/codex-rs/Cargo.toml)，最顶部几行就清晰宣示了它的现代 Rust 工程基座：

```toml
[workspace.package]
version = "0.0.0"
# Track the edition for all workspace crates in one place. Individual
# crates can still override this value, but keeping it here means new
# crates created with `cargo new -w ...` automatically inherit the 2024
# edition.
edition = "2024"
license = "Apache-2.0"
```

值得注意的是它把 **17 个扩展能力** 全部收拢在 `ext/` 目录下：`ext/agent-message-board`、`ext/connectors`、`ext/extension-api`、`ext/multi-env-copy-file`、`ext/goal`、`ext/git-attribution`、`ext/guardian-reviewer`、`ext/guardian-v2`、`ext/guardian-v3`、`ext/history-notes`、`ext/image-generation`、`ext/items`、`ext/memories`、`ext/mcp`、`ext/queue`、`ext/skills`、`ext/web-search`。这种切法最大的威力在于：**想给 Codex 加一个新能力，你不用去改几万行的 `core`，只需新增一个 `ext/` crate 实现统一契约即可**，编译增量速度和代码审阅体验都大幅提升。

## 四、常见误区与 FAQ

**Q1：个人写一个 Coding Agent 也需要拆成 177 个模块吗？**
完全不需要！177 个 Crate 是大型团队并行开发、控制 Rust 增量编译边界和严格隔离依赖方向（例如不让 `arg0` 依赖庞大的 `core`）的产物。如果你是个人或小团队，保持 **5~8 个职责清晰的模块**（协议队列、补丁引擎、策略规则、安全评审、持久化、引擎循环、CLI）就完全够用——第 10 章的 `mini_codex/` 就是最佳示范。

**Q2：为什么 `cli` 和 `apply-patch` 要共用同一个二进制自调用？**
为了零额外依赖部署！通过 `arg0` 识别隐藏标志 `--codex-run-as-apply-patch`，用户只需要下载一个 `codex` 可执行文件，就能同时拥有主程序和独立的补丁工具，不会出现“路径找不到配套小工具”或版本错配的经典环境 Bug。

**Q3：为什么 `core` 之外还单独拆分了 `protocol` 和 `app-server-protocol`？**
因为内部会话状态机契约（`Op` / `Event`）和对外多端 RPC 契约（驱动 IDE / Desktop / Remote）演化节奏不同。拆开之后，核心重构内部细节不会直接把外部插件全打断。

## 五、直接抄作业清单

- [ ] 在任何 Agent 项目立项第一天，就画清“入口 UI / 核心调度 / 副作用执行 / 安全评审 / 持久化” 5 层边界，禁止 UI 直接调 `subprocess`。
- [ ] 把所有跨层交互收敛成强类型消息结构，哪怕用 Python `dataclass` 或 TypeScript discriminated union，也比散落的字典靠谱十倍。
- [ ] 给新功能预留独立的 `extensions/` 目录，让核心循环尽量保持小而稳定。
- [ ] 把单次用户任务的端到端泳道图贴在仓库 README 最前面，让新成员 5 分钟看懂全链路。

## 六、深入一线：第一次打开 `codex-rs` 源码该怎么逛才不迷路？

很多工程师兴致勃勃克隆完 `openai/codex`，一打开 `codex-rs/` 看到上百个文件夹瞬间劝退。这里给你一条“老架构师逛陌生大仓库”的 30 分钟最短路径——按这 5 步读，效率比从字母表 A 逛到 Z 高十倍：

1. **先读协议，再读实现（第 1–5 分钟）**：直接打开 `protocol/src/protocol.rs`，搜索 `enum Op`、`enum EventMsg`、`enum SandboxPolicy` 和 `enum AskForApproval`。只要看懂这四个枚举，你就能在脑海里还原出整个产品 80% 的交互能力、权限开关和边界状态。
2. **顺着 `core/src/session/` 看心脏怎么跳（第 6–12 分钟）**：看 `submission.rs` 理解外界能往核心塞什么操作，看 `mod.rs` 里的 `SUBMISSION_CHANNEL_CAPACITY` 和 `turn.rs` 理解一轮对话如何启动、挂起、恢复和取消。此时完全不用管网络重试或日志细节。
3. **盯紧所有会产生“物理副作用”的出口（第 13–20 分钟）**：依次扫一眼 `apply-patch/src/parser.rs`（改文件）、`core/src/safety.rs`（安全闸门）、`execpolicy-rules/src/decision.rs`（规则判定）以及 `sandboxing/src/seatbelt.rs` / `linux-sandbox/src/seccomp.rs`（操作系统笼子）。看懂这四处，你就彻底摸清 Codex 为什么敢在用户真实代码库里自动改文件、跑命令。
4. **看对外门面与扩展边界（第 21–26 分钟）**：浏览 `app-server-protocol/src/rpc.rs` 和 `ext/` 目录下的 17 个扩展包，搞明白哪些能力是核心必需的，哪些能力是可以按需卸载或替换的业务插件。
5. **最后再看“耐力件”（第 27–30 分钟）**：扫一眼 `rollout/src/lib.rs`、`config-schema/src/main.rs` 和 `keyring-store/src/lib.rs`，体会工业级工具在崩溃恢复、配置校验与秘钥安全上的细致程度。

## 七、把 5 层边界画进你自己的需求评审会

在真实团队里，架构失控往往不是因为谁技术差，而是每次需求评审都在“临时开个小口子”。比如产品经理说：“能不能让终端界面在用户输入 `/clear` 的时候顺手把数据库文件删了？” 如果你顺手在 `tui` 里写了 `std::fs::remove_file(...)`，**第一道防线就已经裂了**——下周桌面端上线 `/clear` 时一定会忘掉这个逻辑，再下周权限审计工具根本拦截不到这次删除。

对照 `codex-rs` 的五层契约，遇到类似需求时正确的问法永远是这三句：

- 这件事是 **表现层交互** 还是 **会话状态变更**？（如果是状态变更，必须定义成 `Op` / RPC 请求穿过队列。）
- 这件事有没有 **磁盘、网络或进程副作用**？（如果有，必须走统一执行层，过策略、过沙箱、记 Rollout。）
- 这件事会不会 **被部分端不需要，或者将来被替换**？（如果是，就把它关进独立的扩展模块里，不要焊进 `core`。）

当你习惯用这三个问题审视每一次 PR 时，哪怕你的项目最初只有 5 个文件，它也会自然长出像 `codex-rs` 一样挺拔、耐改、敢交给团队长期维护的骨架。

## 八、读懂 `codex-rs` 之后的三个“去魅”瞬间

很多初学者刚开始读工业级 Rust 仓库时，容易产生敬畏滤镜，觉得里面的每一行代码都深不可测。真正跟着 5 层地图走一遍，反而会迎来三个非常治愈的“去魅”瞬间：第一，哪怕是 177 个 Crate 的大项目，真正驱动一次对话的骨架依然是“收请求 → 组装上下文 → 调模型 → 过安检 → 执行工具 → 发事件 → 写日志”这七步，没有任何魔法；第二，之所以拆这么多小包，并不是为了炫技，而是为了让编译器帮人类守住边界——比如防止命令行引导程序不小心把整个网络栈和界面依赖拖进来；第三，好架构的标志是“删起来不疼”，你想换掉记忆插件、搜索插件甚至安全审查器版本，只要在 `ext/` 里换一个实现挂载上去就行，核心状态机连一行注释都不用改。
