# 第 4 章：上下文工程、Prompt Cache 保鲜与两层压缩引擎

> **本章一句话心智模型**：把上下文窗口想象成一张面积有限、按厘米计费的办公桌——**平时别动最前面摆好的东西（保住 KV-Cache 折扣），等桌子快堆塌了，先免费扔掉过期的旧草稿纸（旧工具输出），实在还放不下，再请廉价小秘书把老记录折成一页摘要。**

在真实上线过 Agent 的团队里，最烧钱、也最容易把长任务直接搞崩的模块，从来不是「模型不够聪明」，而是 **Context Management（上下文管理）**。这一章我们把 Hermes Agent 最精妙的三份源码讲成大白话：[`agent/prompt_caching.py`](https://github.com/NousResearch/hermes-agent/blob/04033c29c63/agent/prompt_caching.py)（558 行）、[`agent/prompt_builder.py`](https://github.com/NousResearch/hermes-agent/blob/04033c29c63/agent/prompt_builder.py)（1,933 行）和 [`agent/conversation_compression.py`](https://github.com/NousResearch/hermes-agent/blob/04033c29c63/agent/conversation_compression.py)（4,127 行）。

---

## 4.1 先算一笔吓人的账：为什么不保缓存会多花 80%+？

假设你的 Code Agent 帮用户修一个中等 Bug，一共跑了 **20 轮** 工具调用：
- 固定的「系统提示词 + 工具说明书」约 **6,000 Tokens**；
- 每一轮工具返回平均新增 **2,000 Tokens**。

算算第 20 轮时，你发给大模型的单次输入有多长：`6,000 + 19 × 2,000 = 44,000 Tokens`。再把 1~20 轮全部加起来，整场任务累计发出去的输入 Token 高达 **500,000 Tokens（五十万！）**！

现在看两种做法的账单差距（按主流厂商缓存命中 1 折计费）：

| 做法 | 全价计费 Token | 1 折缓存 Token | 实际等价成本 | 首字延迟 |
| :--- | ---: | ---: | ---: | :--- |
| **每轮都改了点前缀（缓存全灭）** | 500,000 | 0 | **500,000 单位** | 越往后越慢，像拖拉机 |
| **严格锁死前缀（Hermes 做法）** | 44,000（首轮+新增） | 456,000 | **89,600 单位（直省 82%！）** | 全程飞快，几乎无感增长 |

这就是为什么 Hermes 宁愿费尽心思把动态信息绕道塞进 `user` 或 `tool` 消息，也绝不允许谁往 System Prompt 里塞一句「当前时间：16:28:05」！

---

## 4.2 Prompt 组装与双滚动检查点：把书签夹在最划算的位置

![Prompt 组装与 KV-Cache 命中原理：把成本压低 5~10 倍的秘密](../assets/diagrams/08-prompt-assembly-cache.png)

看懂图 08 的布局秘诀只有一句话：**「变化越慢的放越前，每轮新增的放最后」**。

1. **🔒 静态前缀（会话全程不动）**：人设与规则 → 工具 Schema 数组 → 启动时读到的项目根 `AGENTS.md` → 启动时快照的 `MEMORY.md`/`USER.md` 与技能简介索引。
2. **📌 双滚动检查点（精打细算用好 4 个断点预算）**：Anthropic 等原生缓存接口通常最多允许打 **4 个** `cache_control` 断点。Hermes 分配得像精算师：
   - 第 1 个断点：钉在 `static_system_prefix`（静态系统提示词）末尾；
   - 第 2 个断点：钉在 `tools[-1]`（整个工具清单）末尾；
   - 第 3、4 个断点：分别钉在**倒数第 2 个**和**最近第 1 个**已完成事务的末尾（`_completed_transaction_endpoint_indexes(messages)[-2:]`）！这样就算最新一轮网络重试或追加了新分片，倒数第二个断点依然稳稳命中。
3. **⚡ 动态后缀（每轮新增的那一点点）**：最新的用户提问、`/steer` 纠偏、工具返回体、以及顺路附在工具返回末尾的子目录 `AGENTS.md`。

### 逐行读懂 `build_prompt_cache_plan()` 的 Copy-on-Write 巧思

打开真实源码 [`agent/prompt_caching.py`](https://github.com/NousResearch/hermes-agent/blob/04033c29c63/agent/prompt_caching.py)：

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
    # 1) 永远先扒掉上一轮/上一家厂商留下的旧标记，绝不污染原始历史！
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

    messages = _strip_prior_decoration(list(api_messages or []))
    marker = _build_marker(cache_ttl)

    # 2) 用 copy.deepcopy 在「临时发送副本」上打标记：换模型时不会把私有字段带歪！
    if messages and isinstance(messages[0], dict) and messages[0].get("role") == "system":
        messages[0] = copy.deepcopy(messages[0])
        _apply_system_cache_markers(
            messages[0], marker, static_system_prefix,
            native_anthropic=True, mark_suffix=False, fallback_to_whole=False,
        )
    planned_tools[-1]["cache_control"] = dict(marker)
    for endpoint in _completed_transaction_endpoint_indexes(messages, native_anthropic=True)[-2:]:
        messages[endpoint] = copy.deepcopy(messages[endpoint])
        _apply_cache_marker(messages[endpoint], marker, native_anthropic=True)
    _split_unmarked_scaffolds(messages)
    return PromptCachePlan(messages=messages, tools=planned_tools)
```

> **翻译成人话**：为什么非要先「剥掉旧标记 → deepcopy → 重新打标记」？因为你今天可能聊到一半从 Claude 切到了 OpenRouter 再切回 LiteLLM 中转——如果不把上一家专用的贴纸撕干净，下一家看到不认识的 `cache_control` 贴纸，直接就给你报 HTTP 400！并且 `tool_part_markers=False` 这个开关专门用来兼容那些不喜欢在 `role: tool` 分片上贴缓存标签的代理网关。

> 💡 **线上踩坑深水区（可先跳过，上线前必看）**：
> - **绝不加载工具自身目录的 `AGENTS.md`**：`agent/prompt_builder.py` 只在启动时从用户当前工作目录 CWD 读取项目规则文件，并且受 `CONTEXT_FILE_MAX_CHARS` 限制。如果不小心把 Hermes 自己安装目录的开发文档读进去了，你的普通日常对话就会突然变成「开发 Hermes 指南」。
> - **量化每次破缓存**：`conversation_loop.py` 接入了 `record_cache_break()` 和 `record_prompt_rebuild()`——只要发生一次非压缩原因的前缀变动，监控仪表盘上立刻记上一笔！

---

## 4.3 眼见为实：看懂 `messages[]` 在两阶段压缩前后的真实变化

在讲五步流水线之前，先看下面这张 **数组下标对比图**（强烈建议点开放大！），你会瞬间明白为什么「粗暴截断最近 10 条」是新手最容易炸 400 的灾难：

![消息数组 messages 两阶段压缩前后可视化对比图](../assets/diagrams/25-compression-before-after.png)

顺着图 25 从左到右看三列，整个压缩逻辑就像透明玻璃一样清楚：

1. **左边「压缩前（94% 即将爆窗）」**：真正占满桌子的根本不是你和 AI 的聊天文字，而是下标 `[3]` 那段 **6,800 字的旧搜索日志** 和下标 `[6]` 那段 **9,200 字的旧报错堆栈**！
2. **中间「Stage 1：免费裁剪旧工具（0 API 成本！）」**：不动最新 N 条工具结果（下标 `[9]` 完好保留），把早期又老又胖的 `[3]` 和 `[6]` 替换成短短一句占位符 `[pruned: 6,800 chars…]`。**一分钱 LLM 账单没花、零延迟、零幻觉风险，窗口占用瞬间从 94% 砸到 32%！** 如果这时候已经回落到预算以下，函数直接返回，根本不用动用摘要模型！
3. **右边「Stage 2：安全切分 + 廉价辅模型摘要（16%）」**：如果对话真的很长，剪完旧工具还是超标，才进入摘要阶段。注意看虚线框——**`assistant(tool_calls)` 和它对应的 `tool` 消息是一对「焊死的连体婴」**，切分点绝不能落进虚线框中间！
   - 反面教材：新手常写 `msgs = [msgs[0]] + msgs[-3:]`，只要 `msgs[-3]` 刚好是一条 `tool` 消息，下一轮 API 立刻报错：`HTTP 400: orphan tool message`！
   - 同时注意图中 `[1] user (<compressed_context>)`：**如果摘要消息后面紧跟着的原尾巴恰好也是一条 `user` 消息（原 `[7]`），必须把它俩合并成一条 `user` 消息**，否则又会犯 `user → user` 连续同角色违规！

---

## 4.4 生产级双层压缩引擎：五步流水线 + 防卡死兜底

![两层上下文压缩引擎：让长任务连续跑几百轮而不爆窗](../assets/diagrams/09-context-compression-pipeline.png)

把图 25 的微观视角拉回到 Hermes 的完整工程实现（图 09），你会发现它多了 **三层生产级护城河**：

1. **内外双层阈值触发**：
   - **外层兜底（Gateway Session Hygiene，默认 85%）**：在 Telegram / Slack 这类长驻聊天里，趁着用户两句话的间隙提前清理卫生，防止用户下次一开口就撞墙。
   - **内层核心（Agent `ContextCompressor`，默认 50%）**：别等到 99% 才压！因为现代大模型在窗口占用过半后就已经开始出现「中间注意力迷失」（Lost in the Middle），早点把老旧废话压好，模型反而更聪明；且附带**溢出失败冷却期（cooldown）**，避免对着肯定超限的请求死循环空转。
2. **摘要流卡死（Stall）三段兜底**：
   线上调辅模型做摘要时，偶尔会碰到对面接口卡死或超时。Hermes 的处理非常老练：
   - 第一次卡死 → 切换 `auxiliary.compression.fallback_chain` 备胎模型重试一次；
   - 再次卡死 → 不再等任何 LLM，直接用**确定性回退摘要**（纯程序提取关键预览骨架）走同一条提交流水线完成折叠！
3. **原地延续（In-Place）+ 租约围栏**：
   - 压缩后给旧记录打标 `_compressed_summary = 1`，**对外维持同一个稳定的 `session_id`**——用户完全感觉不到会话换了皮，桌面端、手机端也不会突然断开。
   - 源码死规矩：**`never a prune committed outside the lease/fence`** —— 任何裁剪和摘要落盘都必须在会话租约锁内原子完成，防止后台压缩覆盖掉用户刚刚发来的新消息。
4. **全端统一 `/compress`**：CLI、TUI、Gateway、ACP 全部调同一个 `compress_now()` 函数，支持 `here [N]`、`focus` 聚焦主题、`--preview` 先预览再决定、`--aggressive` 激进压缩。

---

## 4.5 本章三个最常见翻车点与可抄作业清单

- **翻车点 1**：在 System Prompt 里放 `datetime.now()` 或每次发包重新读取 `MEMORY.md` → **缓存命中率瞬间归零，账单翻 5 倍。**
- **翻车点 2**：用 `messages[-10:]` 粗暴截断 → **一刀切开 `tool_call` 和 `tool`，满屏 HTTP 400。**
- **翻车点 3**：跳过「免费剪旧工具」，每次都把 100KB 日志丢给昂贵主模型重写摘要 → **又慢、又贵、还经常把关键报错行号总结丢了。**

- [ ] 启动时把 System Prompt 算一次 SHA-256 指纹，每轮发包前断言没被意外改动。
- [ ] 实现 **Stage 1（免费剪旧 `tool` 输出）→ Stage 2（不拆连体婴的安全切分 + 辅模型摘要 + 确定性回退）**。
- [ ] 若使用 Anthropic 或支持 `cache_control` 的路由，发包前用 Copy-on-Write 先剥后打标。
- [ ] 摘要块写回历史时检查紧邻的下一条消息是不是 `user`，是的话合并，避免 `user → user` 报错。

---

## 4.6 手把手看懂：一个「看起来无害、其实让账单翻 6 倍」的反面例子

下面这段代码，90% 的开发者都写过：

```python
# ❌ 看起来很贴心，其实是个超级烧钱陷阱！
def build_system_prompt(user_name: str, memory_store) -> str:
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")  # ← 凶手 1：精确到秒！
    recent_mem = memory_store.read_latest()              # ← 凶手 2：每轮重新读盘！
    skills = sorted(list_all_skills())                   # ← 凶手 3：如果中途装了新技能就变！
    return f"你是助理。现在时间：{now}。用户：{user_name}\n记忆：{recent_mem}\n技能：{skills}"
```

每轮调用 `build_system_prompt()` 时，只要时间过了 1 秒钟，哪怕后面接了 50,000 Tokens 的历史记录，云端缓存系统都会冷冷地说：**「抱歉，第 1 行字节变了，请全价重算全部 50,000 Tokens！」**

再看看 **✅ 正确的改造方式**（只需要挪动 3 行代码，成本直降 80%！）：
1. **System Prompt 只在「会话创建那一刻」构建一次**，算好 SHA-256 指纹锁死在对象里；
2. 真需要让模型知道现在几点，**只在用户新发的消息末尾悄悄附带轻量时间标签**（或者精确到「日期」且会话内固定不动）；
3. `memory_store` 和 `skills` 列表同样只在会话启动时拍一张静态快照——中途新学的记忆写入磁盘，**下一场新会话自动生效**！

---

## 4.7 初学者最容易问的 4 个问题（FAQ）

**问 1：估算 Token 一定要装沉重的 `tiktoken` 库吗？**
答：如果是为了精确计费，当然应该读厂商 API 返回的 `usage.prompt_tokens` 真实账单；但如果只是在本地做「要不要触发压缩」的粗略判断，用 **`len(json.dumps(messages, ensure_ascii=False)) // 4`**（或中文占比高时 `// 2.5`）就完全够用了！记得留 15%~20% 的安全余量（比如窗口 128k，阈值设在 64k~100k），绝不要踩着 99% 的红线走钢丝。

**问 2：Stage 1 把旧工具输出剪成 `[pruned tool output: ...]`，万一模型后面突然想重新看那段日志怎么办？**
答：放心，它完全有办法！我们**只裁剪发给大模型的活跃上下文视图**，原始完整输出依然老老实实躺在 SQLite 数据库或磁盘文件里！如果模型真的需要复查某个旧文件，它随时可以重新调一次 `read_file` 或 `session_search`；绝大多数时候，旧搜索列表和旧失败栈看一眼提炼完结论就已经使命完成了。

**问 3：压缩摘要写得太短，把用户最初的核心要求忘了怎么办？**
答：这就是为什么摘要提示词（Prompt）必须要求「**结构化清单**」而不是「请用一段话总结」——强制保留这 5 个栏位效果最好：① **最终目标（不可丢失）**、② **已修改文件及行号**、③ **已验证通过/失败的测试**、④ **做过的关键架构决策与用户约束**、⑤ **当前下一步待办**。另外在 Hermes 里，手动 `/compress` 还支持传入 `focus` 关键词，告诉摘要模型「重点保留哪些细节」！

**问 4：为什么 Hermes 说 `compression` 是「唯一特许打破缓存」的操作，它不怕破缓存费钱吗？**
答：当然怕，所以才要双管齐下——平时死守前缀尽量少触发；真到了 50% 阈值（或快爆窗）触发一次压缩时，虽然那一轮会重新计算缓存前缀，但**上下文体积直接从 80k 骤降到 15k**，后面接下来 20 轮的新缓存不仅便宜得多，而且模型的注意力也重新变得敏锐！长痛不如短痛。
