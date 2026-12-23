# 第 3 章：`AIAgent` 与 43 阶段 Turn Loop 执行内核

> **本章一句话心智模型**：最简 Agent Loop 只有 10 行 `while`；但生产级 Agent 的可靠性，**90% 都藏在溢出压缩、重试冷却、重复熔断、会话租约和宽限收尾这 43 个阶段模块里**。

如果说第 2 章解决了「怎么跟各种大模型说话」，第 3 章就是整套系统的心脏——Agent 是怎么真正**转起来**、怎么在连续执行几十轮工具时保持不死机、不死循环、不撞车、并且优雅收尾的？

这一章我们直接解剖 [`run_agent.py`](https://github.com/NousResearch/hermes-agent/blob/04033c29c63/run_agent.py)（1,644 行）、[`agent/conversation_loop.py`](https://github.com/NousResearch/hermes-agent/blob/04033c29c63/agent/conversation_loop.py)（2,000 行）以及它们周围 **43 个 `agent/turn_*.py` 单职责文件**。

---

## 3.1 `run_agent.py` 与 `AIAgent` 内部解剖

![run_agent.py 与 AIAgent 内部解剖](../assets/diagrams/05-aiagent-anatomy.png)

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

![Turn Loop 状态机全景：43 个 turn_*.py 如何编排一次完整回合](../assets/diagrams/06-turn-loop-20-phases.png)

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

![消息流四大铁律：为什么 Hermes 能跨 37 个模型稳定运行？](../assets/diagrams/07-message-flow-invariants.png)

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
