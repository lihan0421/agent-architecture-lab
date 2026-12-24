# 第 3 章：`AIAgent` 与 43 阶段 Turn Loop 执行内核

> **本章一句话心智模型**：教一个新手写出能跑的 Agent Loop 只需要 10 行 `while`；但真正决定它能不能扛住现实世界里「网络抖动、空响应、半截输出、用户中途插话、预算烧光」的，是**把循环拆成清晰的单职责阶段，并守住每一条消息交替铁律**。

这一章我们直接走进 Hermes 的心脏——[`run_agent.py`](https://github.com/NousResearch/hermes-agent/blob/04033c29c63/run_agent.py)（1,644 行）、[`agent/conversation_loop.py`](https://github.com/NousResearch/hermes-agent/blob/04033c29c63/agent/conversation_loop.py)（2,000 行）和周围 **43 个 `agent/turn_*.py` 文件**。别怕数字大，我们先用一个「餐厅后厨」的类比把它看得清清楚楚。

---

## 3.1 把 `AIAgent` 想象成一位靠谱的「主厨调度员」

![run_agent.py 与 AIAgent 内部解剖](../assets/diagrams/05-aiagent-anatomy.png)

如果把用户点的一道复杂菜比作一次 `run_conversation()` 任务，那 `run_agent.py` 里的 `AIAgent` 就是站在出餐口的**主厨调度员**：

- **对外说话极其简单**：只留两句话——想简单问一句就调 `agent.chat("今天天气如何") -> str`；想拿到完整过程和消息记录就调 `agent.run_conversation(...) -> dict`。
- **对内把活拆给 6 个副手**（如图 05 所示的 6 大 Mixin）：管推理参数的 `ReasoningParamsMixin`、管图片的 `VisionMessagePrepMixin`、管压缩的 `CompressionFacadeMixin`、管数据库存盘的 `SessionPersistenceMixin`、管连接和流式吐字的 `ClientLifecycleMixin` / `StreamDeliveryMixin`，以及**最关键的门卫 `TurnFacadeMixin` + `turn_facade_lease.py`**。
- **门卫的职责：先挂「正在做这道菜」的牌子（Session Turn Lease）！** 想象一下你在手机上连发了两条消息，或者后台定时任务刚好在同一秒也往这个会话里插任务——如果没有租约锁，两个线程会同时往同一个 `messages[]` 里写数据，聊天历史立刻错位打架！抢不到租约的请求必须排队或明确退让。

> 💡 **架构师的诚实反思（写给要自己搭框架的你）**：Hermes 早期把 `AIAgent` 的 6 个副手写成了 Python 多重继承 Mixin；但在根目录 [`AGENTS.md`](https://github.com/NousResearch/hermes-agent/blob/04033c29c63/AGENTS.md) 里，团队已经明确立下新规：**「collaborators are objects, not mixins」**（优先用组合对象，少用多重继承 Mixin）。因为组合对象一眼就能看出谁依赖谁、测试时也更容易替换假对象。我们在第 12 章的 `Mini-Hermes` 里就是完全用干净的组合对象写的！

### 顺手看两个极有工程味的小细节

1. **启动自愈**：`run_agent.py` 在 import 任何复杂业务代码之前，先检查上次执行 `hermes update` 是不是在写文件途中被强杀了（`_early_recovery.restore_interrupted_pull()`），如果是就自动恢复重拉！
2. **防僵尸线程泄漏**：`run_agent.py:148` 有一行看似不起眼的 `_openrouter_prewarm_done = threading.Event()`——因为长驻网关进程里可能会创建成千上万个 `AIAgent` 实例，预热线程**全进程只许起一次**，否则运行三天内存就会被僵尸线程吃光！

---

## 3.2 为什么 10 行 `while` 会演变成 43 个阶段模块？

![Turn Loop 状态机全景：43 个 turn_*.py 如何编排一次完整回合](../assets/diagrams/06-turn-loop-20-phases.png)

初学者常问：「不就是发请求 → 有工具调工具 → 没工具返回文字吗？拆成 43 个文件是不是过度设计？」

**答案恰恰相反——拆开才是为了让你每次改代码时不害怕。** 想象一下把「网络重试、凭证刷新、429 冷却、模型吐空字符串、输出被 `max_tokens` 截断导致半截 JSON、上下文突然爆窗、用户按了 Ctrl+C、预算用光要收尾」全塞进一个 `while` 里，那个函数很快就会超过 2,500 行、嵌套 12 层 `if/else`！到时候你连「改一行重试等待时间」都不敢提交，生怕把中断逻辑弄歪。

Hermes 的做法极其干净：每个阶段单独一个小文件（200~600 行），统一返回一个简单的动作指令 **`action`**——`"next"`（继续下一步）、`"continue"`（重来下一轮）、`"break"`（正常退出循环去收尾）、`"return"`（立刻早退）。打开真实的 [`agent/conversation_loop.py`](https://github.com/NousResearch/hermes-agent/blob/04033c29c63/agent/conversation_loop.py)，核心骨架读起来就像一份清晰的工作流清单：

```python
# 来源：agent/conversation_loop.py:1756-1796 (真实主循环源码)
# 0) 开局可选脚本化预热工具轮（例如某些内置提示词开场需要先读环境）
_prelude_action, _prelude_result = play_prelude(agent, s, prelude)
if _prelude_action == "return":
    return _prelude_result

# 循环入口：只要还有迭代预算，或者触发了「最后 1 次宽限收尾轮」，就继续跑！
while _prelude_action != "break" and allows_another_model_call(agent, s.api_call_count):
    if _run_phase(begin_iteration, agent, s).action == "break":
        break
    _run_phase(prepare_iteration, agent, s)
    _run_phase(route_change_offload, agent, s)
    _run_phase(assemble_api_request, agent, s)

    # 1) 预检门控：预算/用户中断/发包前免费裁剪旧工具输出
    _pg = _run_phase(run_preflight_gate, agent, s)
    if _pg.action == "return":
        return _pg.result
    if _pg.action == "break":
        break
    if _pg.action == "continue":
        continue

    # 2) 给这次物理请求发一个唯一工单号（排查日志神技）
    _run_phase(announce_api_call, agent, s)
    s.api_request_id = agent._current_api_request_id = f"{s.turn_id}:api:{s.api_call_count}"

    # 3) 带指数退避与凭证轮换的 API 重试循环
    early_result = _run_api_retry_loop(agent, s)
    if early_result is not None:
        return early_result

    # 4) 检查重试过程中是否需要重启整轮（比如刚完成了一次上下文压缩）
    _rs = _run_phase(apply_retry_restarts, agent, s)
    if _rs.action == "break":
        break
    if _rs.action == "continue":
        continue

    try:
        # 5) 响应归一化（治好空响应、残缺截断 JSON）
        _ri = _run_phase(normalize_model_response, agent, s)
        if _ri.action == "return":
            return _ri.result
        if _ri.action == "continue":
            continue
        # 6) 全宇宙最简洁的二选一分叉：要调工具走左路，说完人话走右路！
        _v = _run_phase(
            run_tool_round if s.assistant_message.tool_calls else finish_text_response,
            agent, s
        )
```

### 用一张「急救箱清单」记住那三条异常分支

除了正常的 6 步主干（图 06 顶部），生产环境里 90% 的意外都在图 06 中间的三个彩色方框里接住：

1. **紫色框 · 上下文快爆了（`turn_overflow.py` + `turn_context_compaction.py`）**：
   最多允许自动压缩重试 `max_compression_attempts=3` 次。如果遇到「**请求依然超长、压缩器自己又超时了**」的绝望死局，Hermes 不会傻傻地继续把超长请求发给大模型白烧钱，而是直接亮红灯返回 `PRE_LLM_BLOCK_EXIT_REASON` 优雅停机！
2. **红色框 · 厂商抽风了（`turn_retry_state.py` + `turn_recovery_autorecover.py`）**：
   遭遇 429 限流、5xx 抖动、网络断开、空输出时，自动走冷却退避阶梯并尝试切换备用凭证池；同时 `agent/repetition_guard.py` 盯着有没有陷入死循环复读。
3. **橙色框 · 步数用光了，但不想白干（`_budget_grace_call` 宽限轮）**：
   这是用户体验提升最立竿见影的一个小机关！普通框架跑到第 20 轮上限时，直接扔一句冰冷的 `Error: Max iterations reached`，前面 19 轮查出来的宝贵线索全喂了狗。Hermes 则在预算归零时，**悄悄开启最后 1 次「收走所有工具」的宽限轮次**，并在提示里温柔地说：「步数到了，请别再调工具，直接把手头查到的进展总结给用户吧！」

---

## 3.3 消息流四大铁律：用真实 JSON 一眼看懂 `/steer` 与严格交替

![消息流四大铁律：为什么 Hermes 能跨 37 个模型稳定运行？](../assets/diagrams/07-message-flow-invariants.png)

很多新手被 `HTTP 400: messages must alternate roles` 折磨过无数次。这一节我们不背术语，直接摆出 **真实 JSON 数组对比**，你 10 秒就能彻底明白！

### 场景：Agent 正在读文件，用户突然插话纠偏「别全改，只修折扣函数！」

- **❌ 新手写法 A（直接往末尾塞 `user`）：** 如果刚好在两轮文本对话间插进来，就变成了连续两个 `user`——Anthropic / Gemini 当场 400 拒绝服务！
  ```json
  [
    {"role": "user", "content": "帮我重构 pricing.py"},
    {"role": "user", "content": "别全改，只修折扣函数！"}   // ❌ 连续 user，直接 400！
  ]
  ```

- **❌ 新手写法 B（把用户纠偏硬拼接进刚刚落盘的 `tool` 字符串末尾）：**
  ```json
  // 内存里发给模型的 tool 消息被悄悄改写了，但数据库里存的还是原文！
  {"role": "tool", "tool_call_id": "c1", "content": "源码...\n\n用户插话：别全改！"}
  // ❌ 破坏了 append-only 事实账本！下次重放会话或审计日志时两边对不上！
  ```

- **✅ Hermes 的标准合法写法（攒到工具全部返回后，作为独立 `user` 行落位）：**
  ```json
  [
    {"role": "system",    "content": "（整场会话一字节不改）"},
    {"role": "user",      "content": "帮我重构 pricing.py"},
    {"role": "assistant", "content": "", "tool_calls": [{"id": "c1", "function": {"name": "read_file"}}]},
    {"role": "tool",      "tool_call_id": "c1", "content": "1: def apply_discount(...): ..."},
    {"role": "user",      "content": "[User Steer] 别全改，只修折扣函数！"},   // ✅ 全厂商 100% 合法！
    {"role": "assistant", "content": "收到，我只对 apply_discount 做最小补丁。"}
  ]
  ```

仔细品一下 `assistant(tool_calls) → tool → user → assistant` 这四个角色顺序：**它在 OpenAI、Anthropic、Gemini、Codex 全链路 100% 合法，而且内存和 SQLite 数据库完全一模一样，没有任何暗中篡改！**

顺着同一条思路，所有其他「半路冒出来的动态内容」也都严禁碰 `messages[0]`（System Prompt）：
- 用户敲了一个 Skill 斜杠指令（`agent/skill_commands.py`）→ 作为 **`user` 消息**发进去；
- 读深层子目录时发现了那里的局部规范 `AGENTS.md`（`agent/subdirectory_hints.py`）→ 悄悄附在**那次 `tool` 返回体的末尾**（超过 `32,000` 字符头尾截断，仅记日志不弹窗打扰用户）；
- 凌晨 3 点的 Cron 定时巡检 → 另开一个**完全独立的会话**，绝不跑进你的白天主聊天里捣乱。

---

## 3.4 同步主循环 vs 异步事件循环：自研时该选哪条路？

对比 Pi（TypeScript 异步事件流）和 Hermes（Python 同步循环），很多开发者纠结「我用 Python 写到底该不该满屏写 `async / await`？」

- **单会话内部推进（Turn Loop）**：用**同步状态机**在 Python 里幸福感高 10 倍！堆栈报错一眼定位、不会出现异步回调重入把 `self.messages` 改乱、也不用担心到处漏写 `await`。
- **单轮内部的并行工具调用**：局部开个 `ThreadPoolExecutor(max_workers=8)` 就够了。
- **多会话、多平台并发与后台唤醒**：交给外层网关（`gateway/`）的 `asyncio` 事件循环去统筹。

一句话总结：**「外异步、内同步」是 Python Agent 生态最不容易写出幽灵并发 Bug 的黄金结构！**

---

## 3.5 本章可抄作业清单

- [ ] 主循环按 `preflight` → `request_assembly` → `api_call` → `tool_dispatch` → `compaction` → `finalize` 拆出独立步骤，别写 500 行大函数。
- [ ] **必加预算宽限轮**：最后一轮撤掉 `tools` 逼模型做阶段总结，告别冷冰冰的「超过最大轮数」。
- [ ] **必加 `/steer` 纠偏队列**：攒到本轮工具返回后，以独立 `user` 行入队并同步落盘。
- [ ] **必加 Session 租约（Lease）**：同一会话同一时刻只允许一个 turn 写入。
- [ ] **别在 Python 内核里盲目全盘 `async`**：单会话同步 + 网关外层异步最稳。

---

## 3.6 手把手推演：跟踪一次带 `/steer` 和宽限轮的完整回合

光背 43 个阶段文件名没用，我们来亲手走一遍一个「稍微有点曲折」的真实 4 轮任务——假设你让 Agent 排查一个测试失败，它在干活中途被你插话纠偏，而且正好只剩 **3 步迭代预算**：

1. **Iteration 1（正常搜索）**：
   - `preflight` 确认预算 `0 < 3`、System Prompt SHA-256 指纹未变、角色交替合法。
   - 调用大模型 → 返回 `tool_calls: [search_files("timeout")]`。
   - 追加 `assistant(tool_calls)` 和 `tool(搜索结果)` 两条消息到 `messages[]` 和 SQLite。
   - 就在这一秒，你突然想起「对了，只查 `gateway/` 目录，别管测试文件！」于是敲下 `/steer 只查 gateway/ 目录`。这条消息暂时安安静静躺在 `_steer_queue` 队列里，没有立刻强塞进去破坏消息顺序。
2. **Iteration 2（合法插话生效）**：
   - 在上一轮工具结果全部贴完后，循环排空 `_steer_queue`，把 `[User Steer] 只查 gateway/ 目录` 作为**一条独立的 `user` 行**追加到 `tool` 消息后面！
   - 发给大模型的角色顺序是：`system → user → assistant(tool_calls) → tool → user(/steer)` —— 完美合法！
   - 大模型马上看到你的纠偏，聪明地转去调用 `read_file("gateway/run.py")`。
3. **Iteration 3（触顶预算，但还没写总结）**：
   - 大模型刚读完 `gateway/run.py`，想继续调 `read_file("gateway/config.py")`。
   - 循环一看：`iterations == 3 == max_iterations`！换做普通新手框架，这里直接 `raise MaxIterationsError`，前面 3 轮全白干。
   - 但 Hermes 立刻把 `budget_grace_pending = True` 打开！
4. **Iteration 4（宽限收尾轮 · Grace Call）**：
   - 这次发包时，**强行把 `tools` 参数设为 `None`**（收走模型手里的所有工具，断绝它继续乱逛的念头！），并附上一句系统提示：「步数已达上限，请直接基于已有信息总结进展。」
   - 模型乖乖吐出一份清晰的阶段报告：「已定位 `gateway/run.py` 的超时配置，但因步数到达上限尚未核查 `gateway/config.py`，建议下一步检查该文件第 40~80 行。」
   - 释放 Session Lease，任务体面收官！

---

## 3.7 初学者最容易问的 4 个问题（FAQ）

**问 1：为什么 `turn_finalizer.py` 和 `turn_interrupt_exit.py` 要分开？直接放 `finally:` 里不行吗？**
答：小项目完全可以放 `finally:` 里！但 Hermes 面对的是 21 个聊天平台和多租户并发——正常结束要算计费、写完成说明、更新会话标题、触发记忆提取；而用户强行中断还要写一个隐藏的中断占位符行（`hidden_interrupt_placeholder_row`），避免数据库里的最后一条消息停留在没配对的 `assistant(tool_calls)` 状态导致下次续聊直接 400。拆开后各自职责一眼看清。

**问 2：`api_request_id = f"{s.turn_id}:api:{s.api_call_count}"` 这种工单号有什么实际用处？**
答：救命用的！当你线上某次任务花了 2 块钱却只回了一句话，靠这个唯一工单号就能顺藤摸瓜把「这一次物理 HTTP 请求」的完整耗时、重试次数、凭证来源、命中了多少缓存、对应哪个工具调用全部串成一条时间线。强烈建议自己写 Agent 第一天就把这个 1 行 ID 加上！

**问 3：我能不能在 `run_tool_round` 里同时并发跑 10 个工具，越快越好？**
答：要分工具类型！如果是 5 个只读的 `read_file` 或 `search_files`，并发跑确实能把 2.5 秒压成 0.5 秒；但如果是 `patch_file` 改同一个文件，或者 `run_terminal` 一边 `git checkout` 一边 `pytest`，并发就会立刻引发**竞态灾难**。Hermes 用 `_MAX_TOOL_WORKERS = 8` 限制最大并发，并对文件写入加了 scoped path locks（路径锁），安全又快。

**问 4：怎么区分「模型真的完成了任务」还是「它突然偷懒吐了个空字符串」？**
答：一定要单独写一层 `turn_empty_response` 检查！很多模型在触发安全过滤、流式被代理切断或偶尔抽风时，会返回 `content=""` 且 `tool_calls=[]` 且 `finish_reason="stop"`。如果你不检查，用户就会收到一条空白气泡。正确做法是自动识别空输出，轻度重试 1 次，还不行就返回一条明确可读的错误提示说明原因。
