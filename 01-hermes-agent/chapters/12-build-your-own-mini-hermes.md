# 第 12 章：手把手从 30 行裸循环造出你的 `Mini-Hermes`

> **本章一句话心智模型**：**不要一上来就被 1,000 行完整框架吓退！** 最好的学习方式是先亲手写通 **30 行裸循环（Stage 0）**，然后像打游戏升级装备一样，每遇到一个真实痛点就亲手装上一件新护甲——经过 **7 个小台阶**，你就拥有了完整的 **`Mini-Hermes`**！

![从 30 行裸循环到完整 Mini-Hermes：7 步渐进演进路线图](../assets/diagrams/29-mini-hermes-7-stage-evolution.png)

---

## 12.1 马上体验成品：30 秒跑通双模式演示与 11 项测试

在动手拆解每一步之前，先花 30 秒把我们已经为你写好、**零第三方依赖（纯 Python 3.11+ 标准库）** 的 [`mini_hermes/`](https://github.com/lihan0421/agent-architecture-lab/tree/main/01-hermes-agent/mini_hermes/) 跑起来，亲眼看看成品长什么样！

```bash
git clone https://github.com/lihan0421/agent-architecture-lab.git
cd agent-architecture-lab/01-hermes-agent

# ① 跑全部 11 项自动化行为契约测试（验证缓存锁、压缩、FTS5、子代理隔离、宽限轮等）
python3 -m unittest discover -s tests -v

# ② 零 API Key 体验完整 Code Agent 剧本（找 Bug -> 读源码 -> 复现失败 -> Patch -> 复测通过 -> 生成 SKILL.md）
python3 -m mini_hermes.cli --demo code

# ③ 零 API Key 体验完整通用 Agent 剧本（记偏好 -> FTS5 跨会话搜 -> 派发隔离 leaf 子代理 -> 写 MEMORY.md）
python3 -m mini_hermes.cli --demo general
```

下面是从真实运行终端里复制出来的输出：

```text
Ran 11 tests in 0.121s
OK

=== Mini-Hermes Demo: CODE ===
Session: sess_cd33413fea14 | Iterations: 7 | Cache Intact: True
System SHA-256: ccd8da67ac7477a1…
Tokens: prompt=9750, cached=7519, completion=268

--- Tool Trajectory ---
  [Iter 1] search_files -> {"pattern": "apply_discount", "hits": [{"path": "pricing.py", ...}]}
  [Iter 2] read_file    -> {"path": "pricing.py", "start_line": 1, "end_line": 3, ...}
  [Iter 3] run_terminal -> {"exit_code": 1, "stderr": "... FAIL ..."}
  [Iter 4] patch_file   -> {"status": "patched", "path": "pricing.py", "delta_chars": 44}
  [Iter 5] run_terminal -> {"exit_code": 0, "stderr": "... ok ..."}
  [Iter 6] skill_manage -> {"status": "created", "name": "fix-pricing-discount", ...}

=== Mini-Hermes Demo: GENERAL ===
Session: sess_a0fefc0e8285 | Iterations: 5 | Cache Intact: True
System SHA-256: ad5e7c3f2920b66f…
Tokens: prompt=4624, cached=3162, completion=188

--- Tool Trajectory ---
  [Iter 1] memory_manage  -> {"status": "appended", "target": "user", ...}
  [Iter 2] session_search -> {"query": "Prompt Cache", "results": [{"session_id": "sess_69d9763870ab", ...}]}
  [Iter 3] delegate_task  -> {"child_session_id": "sess_ac45eb3e1135", "mode": "leaf_general", "iterations": 2, ...}
  [Iter 4] memory_manage  -> {"status": "appended", "target": "memory", ...}
```

> **接真实大模型也很简单**（DeepSeek / OpenAI / OpenRouter / 通义千问 / 本地 Ollama 全通吃，连 SDK 都不用装）：
> ```bash
> export DEEPSEEK_API_KEY="sk-your-key"
> python3 -m mini_hermes.cli \
>   --mode code \
>   --base-url "https://api.deepseek.com/v1" \
>   --model "deepseek-chat" \
>   --api-key-env DEEPSEEK_API_KEY
> ```

---

## 12.2 渐进式手搓之旅：Stage 0 → Stage 7 逐级升级！

对照图 29，我们一步一步看着一个 **30 行小玩具** 怎么长成 **麻雀虽小五脏俱全的 `Mini-Hermes`**：

### Stage 0：一切的起点 —— 30 行裸循环（先让它动起来！）

别急着想架构，先在脑子里跑通最原始的骨架——其实所有 Agent 的本质都逃不出这 30 行：

```python
# Stage 0：最简裸 Agent Loop（零封装，纯粹演示核心心跳）
def bare_agent(user_prompt: str, call_llm, run_tool) -> str:
    messages = [
        {"role": "system", "content": "You are a helpful coding assistant."},
        {"role": "user", "content": user_prompt},
    ]
    for _ in range(10):
        resp = call_llm(messages)               # ① 问军师：下一步干嘛？
        if not resp.tool_calls:                 # ② 没调工具 → 说完人话，收工！
            messages.append({"role": "assistant", "content": resp.content})
            return resp.content
        messages.append({                       # ③ 把军师的指令原样记在历史里
            "role": "assistant",
            "content": resp.content or "",
            "tool_calls": [tc.to_openai_dict() for tc in resp.tool_calls],
        })
        for tc in resp.tool_calls:              # ④ 挨个叫工人干活，结果贴回历史
            result = run_tool(tc.name, tc.arguments)
            messages.append({"role": "tool", "tool_call_id": tc.id, "content": result})
    return "Oops: hit max iterations"
```

**恭喜！到这一步你已经做出了 L0 级 Agent。** 但只要拿它干 10 分钟真活，你立刻会撞上 7 个痛点——而接下来 Stage 1 ~ 7 正是 **每一步精准消灭一个痛点！**

---

### Stage 1：痛点「换模型要重写 + 报错撑爆上下文」→ 装上 `providers.py` 与 `ToolRegistry`

- **对应模块**：[`mini_hermes/providers.py`](https://github.com/lihan0421/agent-architecture-lab/blob/main/01-hermes-agent/mini_hermes/providers.py)
- **核心升级**：
  1. 用 `ProviderProfile` 收口 `base_url / api_key_env / default_model / aux_model / temperature`（自带 `OMIT_TEMPERATURE` 哨兵！）；
  2. `OpenAICompatTransport` 基于标准库 `urllib.request` 封装超时和 429/5xx 指数退避重试；
  3. 提前建好 **`AuxiliaryRouter`**，给压缩摘要等杂活单独贴上 `purpose="aux_compression"` 标签，方便未来切便宜小模型；
  4. 工具异常统一经过 `bound_error_text()` 截断在 **2,048 字符以内**，绝不让 50KB 栈跟踪炸掉上下文！

```python
# 摘自 mini_hermes/providers.py（OMIT_TEMPERATURE + 指数退避）
if self.profile.temperature is not OMIT_TEMPERATURE and self.profile.temperature is not None:
    payload["temperature"] = self.profile.temperature
...
if exc.code in (429, 500, 502, 503, 504) and attempt + 1 < self.max_retries:
    time.sleep(0.5 * (2**attempt))
    continue
```

---

### Stage 2：痛点「改代码容易覆写丢内容 + 命令卡死」→ 装上安全 `patch_file` 与 `run_terminal`

- **对应模块**：[`mini_hermes/tools.py`](https://github.com/lihan0421/agent-architecture-lab/blob/main/01-hermes-agent/mini_hermes/tools.py)
- **核心升级**：
  1. **防路径逃逸**：所有读写都强制过 `ctx.resolve_safe_path()`，杜绝 `../../etc/passwd` 越界；
  2. **精准单匹配 `patch_file`**：要求 `original.count(target) == 1` 才放行落盘，匹配 0 次或多次直接清晰报错；
  3. **动态 Schema 重写**：绝不在静态描述里乱写其他工具名，只有兄弟工具此刻真的启用了才动态补提示：
     ```python
     # 摘自 mini_hermes/tools.py
     if self.name == "search_files" and "read_file" in active_names:
         desc += " Follow up with `read_file` to inspect specific line ranges."
     if self.name == "patch_file" and "run_terminal" in active_names:
         desc += " Verify edits afterwards with `run_terminal` tests."
     ```
  4. **父进程优先超时回收**：`run_terminal` 用 `start_new_session=True` 开启独立进程组，超时后先 `SIGTERM` 等 `1.5s` 再 `SIGKILL`。

---

### Stage 3：痛点「账单暴涨 + 跑 15 轮爆窗报 400」→ 装上缓存指纹锁与两阶段压缩

- **对应模块**：[`mini_hermes/context.py`](https://github.com/lihan0421/agent-architecture-lab/blob/main/01-hermes-agent/mini_hermes/context.py)
- **核心升级**：
  1. `SystemPromptBuilder` 在开局构建一次后算出 **SHA-256 指纹**，每轮发包前自检没被篡改；
  2. `ContextCompressor` 严格执行两阶段漏斗：**Stage 1 零成本裁剪早期冗长 `tool` 输出**（够用直接返回，省下 100% 摘要费用！）→ **Stage 2 寻找安全切分点（绝不拆散连体婴 `assistant(tool_calls) → tool`）** → 调 `AuxiliaryRouter` 摘要（失败自动降级确定性回退摘要，且合并相邻 `user` 防违规！）：
     ```python
     # 摘自 mini_hermes/context.py
     @staticmethod
     def _is_safe_split_index(messages: list[dict[str, Any]], idx: int) -> bool:
         if idx <= 1 or idx >= len(messages):
             return False
         if messages[idx].get("role") == "tool":
             return False
         prev = messages[idx - 1]
         if prev.get("role") == "assistant" and prev.get("tool_calls"):
             return False
         return True
     ```

---

### Stage 4：痛点「关窗口全忘光 + 找不到上周聊过啥」→ 装上 SQLite WAL + FTS5

- **对应模块**：[`mini_hermes/storage.py`](https://github.com/lihan0421/agent-architecture-lab/blob/main/01-hermes-agent/mini_hermes/storage.py)
- **核心升级**：
  1. 开启 `PRAGMA journal_mode=WAL;` 与外键约束；
  2. `system_prompts` 表按 SHA-256 哈希去重，避免每开一个会话重复落盘同一段长提示词；
  3. 用 `messages_fts`（SQLite FTS5 虚拟表）+ `AFTER INSERT/DELETE/UPDATE` 触发器自动同步索引，配合 BM25 相关性排序实现毫秒级跨会话 `fts_search()`！

---

### Stage 5：痛点「昨天教会的规矩今天又忘了」→ 装上 `MEMORY.md` + `SKILL.md` 自学习闭环

- **对应模块**：[`mini_hermes/memory_skills.py`](https://github.com/lihan0421/agent-architecture-lab/blob/main/01-hermes-agent/mini_hermes/memory_skills.py)
- **核心升级**：
  1. `MemoryStore` 管理 `USER.md` 和 `MEMORY.md`，内置轻量化注入/危险命令安全扫描（例如直接拦截 `ignore previous instructions`、`curl ... | sh`）和字符上限保护；
  2. `SkillRegistry` 解析带 YAML Frontmatter 的 `SKILL.md`，强制 `description <= 60` 字符、单句句号结尾；
  3. **`view()` 永远返回完整技能全文（严禁分页！）**，并在 `.usage.json` 自动记录 `view_count`、`create_count`、`patch_count`。

---

### Stage 6：痛点「死循环、半截报错、中途没法纠偏」→ 装上韧性护栏与控场机制

- **对应模块**：[`mini_hermes/agent.py`](https://github.com/lihan0421/agent-architecture-lab/blob/main/01-hermes-agent/mini_hermes/agent.py)
- **核心升级**：
  1. **严格角色交替守门员**：每轮发包前跑 `validate_role_alternation(self.messages)`；
  2. **合法 `/steer` 纠偏队列**：等本轮全部工具结果追加完后，以独立 `user` 行入队；
  3. **重复死循环熔断**：连续 3 次 `(name, args)` 完全一模一样直接安全停机；
  4. **预算耗尽宽限轮**：`while iterations < max_iterations or budget_grace_pending:` —— 最后一轮收走所有工具（`active_tools = None`），温和催模型做阶段总结！

---

### Stage 7：痛点「长调研塞满主对话」→ 装上隔离 `leaf` 子代理与双模式 CLI

- **对应模块**：[`mini_hermes/agent.py`](https://github.com/lihan0421/agent-architecture-lab/blob/main/01-hermes-agent/mini_hermes/agent.py) + [`mini_hermes/cli.py`](https://github.com/lihan0421/agent-architecture-lab/blob/main/01-hermes-agent/mini_hermes/cli.py)
- **核心升级**：
  1. `delegate_task` 走 Inline 轨道，新建独立 `MiniHermesAgent` 子实例（`leaf_code` / `leaf_general`），**硬性剥离 `delegate_task` 和 `memory_manage`**，记录 `parent_session_id` 到同一份 SQLite 谱系表，只把最终精炼摘要交还主对话；
  2. `cli.py` 提供 `--mode code` / `--mode general` / `--mode full` 切换（如图 29 下半所示），并内置 `/mode`、`/compress`、`/skills`、`/memory`、`/search`、`/steer`、`/stats` 斜杠指令；
  3. 全套核心不变量由 [`tests/test_mini_hermes.py`](https://github.com/lihan0421/agent-architecture-lab/blob/main/01-hermes-agent/tests/test_mini_hermes.py) 的 **11 项行为契约测试** 守护。

---

## 12.3 `Mini-Hermes` 完整模块蓝图速查

![从零手搓 Mini-Hermes 实战蓝图（8 模块全解析）](../assets/diagrams/23-mini-hermes-blueprint.png)

| `mini_hermes/` 文件 | 对应原版 Hermes 模块 | 你能直接复用的核心能力 |
| :--- | :--- | :--- |
| `__init__.py` | `run_agent.py` 导出 | 简洁公开 API 入口 |
| `providers.py` | `providers/base.py` + `auxiliary_client.py` | 声明式 `ProviderProfile`、零依赖 HTTP 退避、`AuxiliaryRouter`、零 Key 演示剧本 |
| `storage.py` | `persistence/sqlite/_schema_ddl.py` | WAL、`system_prompts` 哈希去重、FTS5 触发器全文检索 |
| `memory_skills.py` | `agent/memory_manager.py` + `skills/` | `USER.md`/`MEMORY.md` 安全读写、`SKILL.md` 全文读取、`.usage.json` |
| `tools.py` | `tools/registry.py` + `schemas.py` + `builtin/files/` | `TOOLSETS` 双模式、动态 Schema 重写、单匹配 `patch_file`、安全进程回收 |
| `context.py` | `prompt_caching.py` + `conversation_compression.py` | SHA-256 缓存锁 + 两阶段无损安全压缩 |
| `agent.py` | `conversation_loop.py` + `inline_tool_executors.py` + `subagents/` | 分阶段循环、角色校验、`/steer`、宽限轮、重复熔断、隔离 `leaf` 子代理 |
| `cli.py` | `cli.py` | 薄外壳 REPL + `--demo code` / `--demo general` |

---

## 12.4 把它改造成你的专属王牌 Agent：三条进阶路线

1. **路线 A → 强力 Code Agent（对标 Claude Code / Pi）**：
   - 把 `OpenAICompatTransport` 升级支持 SSE 流式输出；
   - 加上 **`execute_code`**（受限 Python 子进程或 QuickJS WASM RPC，第 6.4 节）；
   - 给 `tools.py` 加上第 5 章的 **过期基线账本（`staleness ledger`）**、**改完自动跑 `py_compile`/`ruff`/`tsc`** 以及 **`v4a` 多文件补丁**。
2. **路线 B → 个人全能助理（对标 Hermes Desktop / 飞书&Telegram Bot）**：
   - 接上 Telegram Bot 或飞书长连接外壳，第一天就把第 9 章的 **双重守卫**（`/stop`、`/approve` 穿透排队）和 **流式四契约** 写进单测；
   - 加一个独立会话的 **Cron 定时器**（每天早上总结邮件/GitHub 动态），加一个每周自动归档旧技能的 **Curator** 任务。
3. **路线 C → 团队级可靠 Agent 平台**：
   - 引入第 10 章的 **Fail-Closed `SecretScope`** 支撑多账号；
   - 引入 Pi Durable 的 **意图先于副作用日志** 支持崩溃续跑；
   - 建立回归 **Eval 评测集**，每次换模型或改 Prompt 一键对比得分！

---

## 写在最后

回望这 12 章的旅程，我们从一个「30 行 `while` 循环」开始，一步步看清了顶级开源 Agent 是怎么守住成本底线（Byte-Stable Cache）、怎么在爆窗边缘优雅续命（两阶段安全压缩）、怎么小心翼翼动手术改代码（`v4a` + 过期账本 + 语法体检 + 周期护栏）、怎么越用越懂你（FTS5 + `MEMORY.md` + `SKILL.md` + Curator）、怎么派出不闯祸的分身（`leaf` 子代理）、怎么安全接入 21 个聊天平台（双守卫 + 流式四契约），最后把所有精华浓缩进了一套 **你现在就能跑、就能改的 `Mini-Hermes`**。

如果这份教程帮你省下了哪怕几天的踩坑时间，欢迎给仓库 [lihan0421/agent-architecture-lab](https://github.com/lihan0421/agent-architecture-lab) 点颗 Star，然后打开 `mini_hermes/tools.py`，加上属于你的第一个专属工具吧！

---

## 12.5 三个立竿见影的动手改造练习（附验收标准）

光跑通 `--demo` 只能算看懂了 60%；下面 3 个练习每个只需要 20 分钟，做完你就真正把 `Mini-Hermes` 变成自己的东西了：

### 练习 1：给 `tools.py` 加上「过期基线账本（`staleness ledger`）」
- **目标**：复刻第 5 章 `tools/builtin/files/state.py` 的核心防御！
- **改动步骤**：
  1. 在 `ToolContext` 里加一个字典 `read_hashes: dict[str, str] = field(default_factory=dict)`；
  2. 在 `_tool_read_file()` 读取文件后，顺手记录该文件的 SHA-256 哈希；
  3. 在 `_tool_patch_file()` 准备写入前，如果该文件在 `read_hashes` 里存在记录、且当前磁盘哈希不一致，立刻拒绝写入并返回明确提示：「文件已被外部修改，请重新调用 `read_file`！」
- **验收**：写一条单测——`read_file` → 手动修改文件 → 调 `patch_file` → 断言返回 error 且没有覆盖外部改动！

### 练习 2：给 `agent.py` 加上「`A,B,A,B` 周期循环提醒」
- **目标**：复刻第 5 章 `agent/tool_guardrails.py` 的精髓——**温和纠偏而不是粗暴杀掉会话！**
- **改动步骤**：
  1. 把 `_recent_tool_sigs` 扩展为长度 `12`、记录 `(name, args, result_hash)` 的滑动队列；
  2. 每轮结束检查周期 `p in (1, 2, 3, 4)`，如果 `recent[-p:] == recent[-2*p:-p]`，就在最近一条 `tool` 消息末尾附上一句提示：`"[Guardrail Notice] Detected repeating call cycle; please change approach or summarize directly."`
- **验收**：写一条单测模拟 `search → read → search → read`，断言第 4 轮工具结果里出现了提醒文本！

### 练习 3：给 `cli.py` 加上一个属于你自己的专属 `SKILL.md`
- **目标**：亲自体验第 1 章 Footprint Ladder **L2 层（零核心代码改动，赋予 Agent 新本领）** 的爽感！
- **改动步骤**：在 `.mini_hermes/skills/my-git-review/SKILL.md` 里写一篇 ≤100 行的代码审查 SOP（注意 frontmatter 里的 `description` 严格 ≤60 字符、句号结尾！），然后运行 `--mode code` 输入 `/skills` 检查是否自动出现在索引里，并让模型在真实仓库里按手册做一次 Review！

---

## 12.6 11 项行为契约测试全览（怎么读它们最划算？）

打开 [`tests/test_mini_hermes.py`](https://github.com/lihan0421/agent-architecture-lab/blob/main/01-hermes-agent/tests/test_mini_hermes.py)，你会发现每条测试都精准对应前 11 章里的一个核心不变量：

| 测试用例名称 | 守住的铁律 | 对应章节 |
| :--- | :--- | :--- |
| `test_prompt_cache_prefix_byte_stability` | 会话中途写入新记忆，本场 System Prompt 指纹依然不变 | 第 1、4 章 |
| `test_role_alternation_and_steer_injection` | `/steer` 落在 `tool` 之后，严格合法无 `user→user` | 第 3 章 |
| `test_two_stage_compression_prunes_tools_before_llm` | 免费剪旧工具够用时，`aux_router.call_count == 0` | 第 4 章 |
| `test_two_stage_compression_never_splits_tool_pairs` | 摘要压缩绝不拆开 `assistant(tool_calls) → tool` | 第 4 章 |
| `test_sqlite_fts5_session_search` | `system_prompts` 哈希去重为 1 行 + 跨会话 BM25 命中 | 第 7 章 |
| `test_memory_and_skill_closed_loop` | 拦截注入文本、技能全文读取无分页、`.usage.json` 准确 | 第 7 章 |
| `test_code_agent_e2e_patch_and_verify` | 端到端真改代码、跑单测全绿并沉淀 `SKILL.md` | 第 5、12 章 |
| `test_subagent_isolation_and_leaf_restrictions` | 子代理独立会话且不含递归/写记忆工具 | 第 8 章 |
| `test_iteration_budget_grace_call` | 步数耗尽后触发恰好 1 次撤工具的宽限收尾轮 | 第 3 章 |
| `test_tool_error_truncation_bound` | 10KB 超大报错被截断在安全长度内 | 第 6 章 |
| `test_toolset_mode_switching_code_vs_general` | 双模式工具集隔离且动态 Schema 提示准确生效 | 第 6、12 章 |
