# 第 7 章：App-Server 统一协议与多智能体协作

> **一句话心智模型**：先把 Core 包成一套强类型、能自动导出 TS/JSON Schema 的 **App-Server 协议**，所有端就都只是薄皮肤；多智能体则用 **“单父树形拓扑图 + 持久化留言板”** 取代容易死锁的网状互调。

![App-Server 统一协议与多端驱动架构](../assets/diagrams/10-app-server-protocol.png)

## 一、为什么“终端 UI 里写业务逻辑”会毁掉你的多端扩张？

几乎所有爆火的 AI 编程工具都会走过同一段痛苦的弯路：

- 第 1 个月：大家只想做个酷炫的 CLI，顺手把模型重试、配置合并、审批弹窗和状态存储全写进了终端界面模块里。
- 第 3 个月：老板说“我们要上 VS Code 插件！”——工程师只好把 CLI 逻辑复制粘贴改出一份 TypeScript 版。
- 第 6 个月：老板又说“桌面 App 和云端网页版也安排上！”——从此同一套策略 Bug 要在三个仓库修三遍，IDE 能用的新工具 CLI 上没有，桌面端和终端恢复会话的格式还对不上。

Codex 干脆一步到位，围绕 [`codex-rs/app-server`](https://github.com/openai/codex/tree/968b740/codex-rs/app-server) 构建了一整套 6 Crate 矩阵：`app-server`、`app-server-protocol`、`app-server-transport`、`app-server-daemon`、`app-server-client` 和 `app-server-remote-client`。**无论是终端 TUI、IDE 插件、桌面端 App 还是远程客户端，底层跑的都是同一个 `app-server` 中枢！**

## 二、源码冷知识：一个故意“不合规”的精简 JSON-RPC

打开 [`codex-rs/app-server-protocol/src/rpc.rs`](https://github.com/openai/codex/blob/968b740/codex-rs/app-server-protocol/src/rpc.rs)，第 1–2 行注释简直诚实得可爱：

```rust
//! We do not do true JSON-RPC 2.0, as we neither send nor expect the
//! "jsonrpc": "2.0" field.

#[derive(Debug, Clone, PartialEq, Deserialize, Serialize, JsonSchema, TS)]
#[serde(untagged)]
pub enum JSONRPCMessage {
    Request(JSONRPCRequest),
    Notification(JSONRPCNotification),
    Response(JSONRPCResponse),
    Error(JSONRPCError),
}
```

它务实地省掉了每条消息里毫无信息量的 `"jsonrpc": "2.0"` 冗余字段，同时完整保留了：

- 兼容字符串与整数的 `RequestId`；
- 跨端全链路追踪的 `W3cTraceContext`；
- **Rust 单一真源（Single Source of Truth）**：通过 [`app-server-protocol/src/lib.rs`](https://github.com/openai/codex/blob/968b740/codex-rs/app-server-protocol/src/lib.rs) 导出的 `generate_ts()` 和 `generate_json()`，直接从 Rust 结构体自动生成 TypeScript 定义与 JSON Schema 夹具（fixture），让 CI 强校验前后端协议绝不漂移。

而在服务端，`app-server-daemon` 负责守护进程生命周期、远程控制客户端接入、自动更新策略以及崩溃后的线程恢复（`daemon_thread_recovery.rs`），`app-server/src/turn_cost_worker.rs` 则在后台异步估算会话开销，丝毫不拖慢主交互链路。

## 三、多智能体协作：拓扑图 + 角色 + 留言板

![多智能体协作：拓扑图 + 角色 + 消息板](../assets/diagrams/11-multi-agent-message-board.png)

当任务大到单个上下文装不下时（比如同时重构前端、后端和测试），我们就需要派生多个子 Agent 并行干活。但多智能体最容易翻车的不是“模型不够聪明”，而是**协调失控**：Agent A 等 Agent B，Agent B 又反过来问 Agent A，瞬间死锁烧穿预算；或者父会话都删了，后台还剩十几个孤儿线程默默跑着。

Codex 用三个职责极其清晰的组件解决了这个难题：

### 1. `agent-graph-store`：单父树形拓扑与生命周期边

打开 [`codex-rs/agent-graph-store/src/store.rs`](https://github.com/openai/codex/blob/968b740/codex-rs/agent-graph-store/src/store.rs) 和 [`types.rs`](https://github.com/openai/codex/blob/968b740/codex-rs/agent-graph-store/src/types.rs)：

```rust
/// Lifecycle status attached to a directional thread-spawn edge.
#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize, Deserialize)]
#[serde(rename_all = "snake_case")]
pub enum ThreadSpawnEdgeStatus {
    /// The child thread is still live or resumable as an open spawned agent.
    Open,
    /// The child thread has been closed from the parent/child graph's perspective.
    Closed,
}
```

每个子线程最多只有**一个持久化父线程**（`child_thread_id has at most one persisted parent`），边状态极其克制，只有 `open` 和 `closed`。因为拓扑严格保持有向树形且列表顺序稳定，所以重启恢复时能确定性地合并内存活状态与持久化图状态。

### 2. `agent-roles`：可发现、可校验的角色配置

[`codex-rs/agent-roles`](https://github.com/openai/codex/tree/968b740/codex-rs/agent-roles/src) 负责自动发现与加载角色定义（`AgentRoleConfig`），比如专门读代码的 `researcher`、专门写补丁的 `implementer`、专门挑刺的 `reviewer`，各自携带独立的指令模板与权限边界，通过 `MultiAgentRoleInstructions` 精准注入会话。

### 3. `message-board` 生态：异步留言板解耦

与其让十个子 Agent 网状互调 RPC，Codex 引入了一套共享留言板（[`message-board`](https://github.com/openai/codex/tree/968b740/codex-rs/message-board/src)、[`ext/agent-message-board`](https://github.com/openai/codex/blob/968b740/codex-rs/ext/agent-message-board/src/lib.rs)、[`agent-message-board-host`](https://github.com/openai/codex/blob/968b740/codex-rs/agent-message-board-host/src/lib.rs)）：

- 存储层抽象支持 `InMemory`（测试与临时会话）和 `LocalBoard`（SQLite 持久化）以及 `RemoteAgentMessageBoard`（跨机共享）。
- 宿主页签文档明确强调一条防雪崩铁律：**查询留言板时绝不会偷偷启动或恢复离线接收者**（*"It never starts or restores recipients during lookup"*）——消息先安安静静躺在板上，等对应代理轮次到来再调度处理。
- 更妙的是，永久删除会话时复用宿主的清理回调，把图边和留言板记录一并回收；而且第 6 章的 `ext/guardian-v3` **直接复用了同一套 `LocalBoard`** 作为安全审查证据板！

## 四、常见误区与 FAQ

**Q1：如果我只做一个终端工具，有必要一上来就拆 `app-server` 吗？**
至少把“核心引擎进程/库”和“终端渲染层”分开，并保持协议字段都是纯 JSON 可序列化的。等到哪天真的要接 Web 或 IDE，加一层 stdio/WebSocket 传输壳只需半天。

**Q2：为什么不干脆直接用标准 JSON-RPC 2.0？**
标准 JSON-RPC 2.0 生态很好，但内部私有进程通信省掉冗余字段能减负；关键是**契约自动化导出（TS/JSON Schema）**，这比纠结版本号字符串重要得多。

**Q3：多智能体用得越多越好吗？**
绝对不是！能用单 Agent + Code Mode 解决的任务不要强行拆子 Agent，因为每次派生都意味着冷启动上下文与协调成本；真正适合派生的场景是**可并行、彼此文件边界清晰、需要独立视角审计**的子任务。

## 五、直接抄作业清单

- [ ] 保持对外协议“单一真源”：用工具从后端类型自动生成前端 TypeScript 类型与 JSON Schema。
- [ ] 把多智能体拓扑限制为单父树形（每个子线程有且仅有一个父线程），明确 `open` / `closed` 状态机。
- [ ] 用共享留言板替代网状点对点 RPC，并强制“查消息不自动唤醒离线 Agent”。
- [ ] 给会话删除设计统一的级联清理回调，防止子线程和留言板留下孤儿数据。

## 六、实战透视：一个典型的 App-Server 跨端会话如何做到“断线重连不丢进度”？

假设你正在用桌面 App 看着 Codex 跑一个耗时 3 分钟的大型重构任务，中途不小心合上笔记本电脑去喝了杯咖啡。如果核心逻辑跑在前端窗口进程里，一休眠连接断开，这 3 分钟的进度当场灰飞烟灭。

而在 `app-server` + `app-server-daemon` 架构下，整个过程非常从容：

1. **宿主守护进程常驻**：真正持有会话线程状态机、沙箱子进程和 Rollout 写入句柄的是后台托管的 `app-server-daemon`，而不是随时可能重启的 UI 窗口。
2. **UI 只是可随时插拔的观察者**：当你重新打开桌面 App（甚至换用终端 CLI 连进同一个守护进程）时，客户端发送一次带线程 ID 的订阅/恢复请求，`app-server-protocol` 里的 `live_thread_projection` 和 `thread_history_projection` 会立刻把历史事件与当前最新状态投影到画面上。
3. **跨端审批接力**：哪怕任务是在命令行里发起的，只要连着同一个后台服务，你在桌面端看到审批弹窗并点击同意，指令一样会精准回传给等待中的 Turn 继续执行。

这也顺便解释了为什么 `app-server-protocol` 要专门拆分 `v1` 和 `v2` 并导出 JSON Schema 测试夹具——**一旦你的后端要同时服务好几个更新节奏完全不同的客户端，协议向后兼容性就是生命线！**

## 七、多智能体最容易踩的 3 个现实大坑（以及 Codex 怎么避开的）

在各种 AI 黑客松里，多智能体 Demo 看起来总是酷炫无比；但在真实工程代码库里，最常发生的却是下面三种翻车现场：

- **坑 1：两个写 Agent 同时改同一个文件，互相覆盖。**
  在没有明确文件所有权分工时，并行派两个修改者只会制造无穷无尽的 Merge Conflict。正确做法是：**只读调研（researcher）和审查（reviewer）可以大胆并行，真正写文件的执行者尽量按目录/模块划分互斥边界，或通过串行队列与工作树（`codex-rs/worktree`）物理隔离！**
- **坑 2：子 Agent 疯狂刷屏互发消息，1 分钟烧干 Token 预算。**
  Codex 的留言板宿主严格遵守“查板不强行唤醒对方”，把所有通知走常规调度排队，并在拓扑层用单父树形控制层次深度，杜绝两个子 Agent 陷入礼貌互道“谢谢/不用谢”的死循环。
- **坑 3：主任务结束了，但派生出的子进程还在后台偷偷吃 CPU 和费用。**
  通过 `agent-graph-store` 持久化记录每一条 `Open` / `Closed` 边状态，主会话收口或删除时能顺着树形结构精准发现并关闭/回收所有存活子线程，不留一丝系统垃圾。

记住一句话：**多智能体的上限取决于协作契约，下限取决于垃圾回收。**

## 八、从“单机工具”迈向“团队基础设施”的那道门槛

观察一个开源 Coding Agent 能不能长成真正的平台级产品，看它有没有 `app-server` 这一层就够了。个人玩具通常假设“此时此刻屏幕前只有一个人、一个终端窗口、一条同步对话”；而真正的平台必须同时面对后台常驻任务、IDE 侧边栏、桌面图形审批、远程云端执行器、以及主从协作的多代理树。`codex-rs` 宁愿在前期多花精力维护 `app-server-protocol` 的 TypeScript 和 JSON Schema 自动导出，也不让任何前端直接触碰内部核心结构——这份克制换来的回报是巨大的：每当团队新增一个交互终端，底层安全策略、沙箱边界、会话恢复和计费统计全部零成本自动继承，彻底告别多端不一致的维护噩梦。
