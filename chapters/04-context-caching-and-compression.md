# 第 4 章：上下文工程、Prompt Cache 保鲜与两层压缩引擎

> **本章一句话心智模型**：上下文工程是 Agent 的「内存管理操作系统」——平时靠 **Byte-Stable 静态前缀 + 双滚动检查点** 让 KV-Cache 命中率死守高位，逼近窗口上限时靠 **免费裁剪 → 安全切分 → 廉价摘要 → 确定性兜底** 四级漏斗无损续命。

如果问一个真正上线过 Agent 的工程师：「最烧钱、也最容易把长任务搞崩的模块是什么？」答案几乎 100% 是 **Context Management（上下文管理）**。

这一章我们深度拆解 Hermes Agent 的三把手术刀：[`agent/prompt_caching.py`](https://github.com/NousResearch/hermes-agent/blob/04033c29c63/agent/prompt_caching.py)（558 行）、[`agent/prompt_builder.py`](https://github.com/NousResearch/hermes-agent/blob/04033c29c63/agent/prompt_builder.py)（1,933 行）以及 [`agent/conversation_compression.py`](https://github.com/NousResearch/hermes-agent/blob/04033c29c63/agent/conversation_compression.py)（4,127 行）。

---

## 4.1 Prompt 组装与 KV-Cache 命中原理

![Prompt 组装与 KV-Cache 命中原理：把成本压低 5~10 倍的秘密](../assets/diagrams/08-prompt-assembly-cache.png)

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

![两层上下文压缩引擎：让长任务连续跑几百轮而不爆窗](../assets/diagrams/09-context-compression-pipeline.png)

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
