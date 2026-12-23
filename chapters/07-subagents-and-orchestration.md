# 第 7 章：多 Agent 编排与子代理委派（`agent/subagents/`）

> **本章一句话心智模型**：子代理（Subagent）的第一价值不是「炫技多角色扮演」，而是**用隔离的临时上下文吞噬海量探索噪音，只把高密度的验证结论交还给主对话**。

当一个复杂任务需要同时「排查前端构建错误、翻阅 15 个后端文件、对比 3 篇 API 文档」时，如果在同一个主会话里顺序做完，你的上下文窗口很快就会塞满 80,000 Tokens 的垃圾中间日志，主模型注意力彻底涣散，而且串行执行慢如蜗牛。

Hermes 在 [`agent/subagents/`](https://github.com/NousResearch/hermes-agent/tree/04033c29c63/agent/subagents/)（核心模块：`spawn.py` 782 行、`batch.py` 686 行、`background.py` 1,608 行、`routes.py` 397 行）构建了一套非常成熟的 **`delegate_task` 委派体系**，把并发、角色、路由、中断和孤儿进程全部管得井井有条。

![多 Agent 编排：delegate_task 隔离、分层角色与可靠交付](../assets/diagrams/17-subagent-delegation.png)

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
