# 第 10 章：从零手搓 `Mini-Hermes` 完整实战指南

> **本章一句话心智模型**：**读懂 100 篇架构解析，不如亲手跑通一套 8 模块、零第三方依赖、自带 11 项契约测试的 Agent 骨架。** 把它跑通的那一刻，你才真正拥有了「随时造一个自己的 Code Agent 或通用 Agent」的自由。

![从零手搓 Mini-Hermes 实战蓝图（8 模块全解析）](../assets/diagrams/23-mini-hermes-blueprint.png)

---

## 10.1 马上跑起来：30 秒验证双模式端到端运行

我们已经在教程目录的 [`mini_hermes/`](https://github.com/lihan0421/hermes-agent-tutorial/tree/main/mini_hermes/) 中实现了一套 **纯 Python 3.11+ 标准库（零第三方必装依赖）** 的教学级完整框架，并且内置了无需 API Key 即可确定性运行的 **`--demo code`** 与 **`--demo general`** 两大实战剧本！

打开终端，进入 `hermes-agent-tutorial/` 目录，直接运行下面三条命令：

```bash
git clone https://github.com/lihan0421/hermes-agent-tutorial.git
cd hermes-agent-tutorial

# 1. 运行全部 11 项行为契约测试（验证缓存锁定、压缩、FTS5、子代理隔离、宽限轮等）
python3 -m unittest discover -s tests -v

# 2. 零 API Key 体验完整 Code Agent 剧本（搜索 -> 读代码 -> 复现失败测试 -> 精准 Patch -> 复测通过 -> 沉淀 SKILL.md）
python3 -m mini_hermes.cli --demo code

# 3. 零 API Key 体验完整通用 Agent 剧本（写 USER.md -> FTS5 跨会话检索 -> 派发隔离 leaf 子代理 -> 写 MEMORY.md）
python3 -m mini_hermes.cli --demo general
```

下面是从本机**真实执行**捕获的运行输出（非虚构示例！）：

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

### 接上你的真实大模型立刻开聊

只要你有任意 OpenAI 兼容接口（OpenAI / DeepSeek / OpenRouter / Qwen DashScope / 本地 Ollama / vLLM / LM Studio），不需要装任何 SDK，直接一行命令启动交互式 REPL：

```bash
# 例 1：接入 DeepSeek 做 Code Agent
export DEEPSEEK_API_KEY="sk-your-key"
python3 -m mini_hermes.cli \
  --mode code \
  --base-url "https://api.deepseek.com/v1" \
  --model "deepseek-chat" \
  --api-key-env DEEPSEEK_API_KEY

# 例 2：接入本地 Ollama 做通用 Agent（主辅模型分离）
python3 -m mini_hermes.cli \
  --mode general \
  --base-url "http://localhost:11434/v1" \
  --model "qwen3:14b" \
  --aux-model "qwen3:4b"
```

REPL 内置的斜杠指令：`/mode code|general|full`、`/compress`、`/skills`、`/memory`、`/search <关键词>`、`/steer <纠偏消息>`、`/stats`、`/help`、`/quit`。

---

## 10.2 八大模块逐个精讲：真实源码如何呼应前 9 章？

下面这张映射表把 `mini_hermes/` 的 8 个文件与原版 Hermes Agent v1.0.6 一一对应：

| `mini_hermes/` 模块 | 对应原版 Hermes 模块 | 浓缩保留的核心不变量 |
| :--- | :--- | :--- |
| [`__init__.py`](https://github.com/lihan0421/hermes-agent-tutorial/blob/main/mini_hermes/__init__.py) | `run_agent.py` 导出 | 清晰公开 API 表面 |
| [`providers.py`](https://github.com/lihan0421/hermes-agent-tutorial/blob/main/mini_hermes/providers.py) | `providers/base.py` + `auxiliary_client.py` | `ProviderProfile`、`OMIT_TEMPERATURE`、`OpenAICompatTransport` 指数退避、`AuxiliaryRouter` |
| [`storage.py`](https://github.com/lihan0421/hermes-agent-tutorial/blob/main/mini_hermes/storage.py) | `persistence/sqlite/_schema_ddl.py` | SQLite WAL、`system_prompts` 哈希去重、`messages_fts` FTS5 触发器同步 + BM25 排序 |
| [`memory_skills.py`](https://github.com/lihan0421/hermes-agent-tutorial/blob/main/mini_hermes/memory_skills.py) | `agent/memory_manager.py` + `skills/` | `MEMORY.md`/`USER.md` 安全扫描、`SKILL.md` Frontmatter、≤60 字索引、**全文读取严禁分页**、`.usage.json` |
| [`tools.py`](https://github.com/lihan0421/hermes-agent-tutorial/blob/main/mini_hermes/tools.py) | `tools/registry.py` + `schemas.py` + `process_registry_termination.py` | 声明式注册、`TOOLSETS` 双模式、动态 Schema 跨工具提示、2048 字符错误截断、单匹配 `patch_file`、进程组先 `SIGTERM` 再 `SIGKILL` |
| [`context.py`](https://github.com/lihan0421/hermes-agent-tutorial/blob/main/mini_hermes/context.py) | `agent/prompt_builder.py` + `prompt_caching.py` + `conversation_compression.py` | 字节锁定 SHA-256 指纹 + 两阶段压缩（先零 LLM 剪旧工具，再安全切分 + 辅模型摘要 + 确定性回退） |
| [`agent.py`](https://github.com/lihan0421/hermes-agent-tutorial/blob/main/mini_hermes/agent.py) | `agent/conversation_loop.py` + `inline_tool_executors.py` + `subagents/` | 分阶段 Turn Loop、严格角色交替断言、`/steer` 合法落位、重复熔断、宽限轮、隔离 `leaf` 子代理 |
| [`cli.py`](https://github.com/lihan0421/hermes-agent-tutorial/blob/main/mini_hermes/cli.py) | `cli.py` | 薄外壳 REPL + `--demo code` / `--demo general` 双剧本 |

### 核心精讲 1：`providers.py` —— 零依赖 HTTP 协议层与主辅分流

`OpenAICompatTransport` 只使用 Python 标准库 `urllib.request`，却完整实现了生产级所需的超时控制、429/5xx 指数退避重试、`OMIT_TEMPERATURE` 哨兵跳过温度字段、以及 `cached_tokens` 用量提取：

```python
# 摘自 mini_hermes/providers.py
if self.profile.temperature is not OMIT_TEMPERATURE and self.profile.temperature is not None:
    payload["temperature"] = self.profile.temperature
...
if exc.code in (429, 500, 502, 503, 504) and attempt + 1 < self.max_retries:
    time.sleep(0.5 * (2**attempt))
    continue
```

而 `AuxiliaryRouter` 把摘要请求定向到 `profile.effective_aux_model()`，并显式标记 `purpose="aux_compression"`，彻底与主推理调用解耦。

### 核心精讲 2：`context.py` —— 安全切分点校验（绝不拆散 `tool_call/tool`）

压缩器里最致命的一行逻辑就是 `_is_safe_split_index()` —— 只要它守住了，你的 Agent 永远不会在压缩后收到「orphan tool message」的 HTTP 400：

```python
# 摘自 mini_hermes/context.py
@staticmethod
def _is_safe_split_index(messages: list[dict[str, Any]], idx: int) -> bool:
    """绝不直接切开 assistant(tool_calls) -> tool 原子事务！"""
    if idx <= 1 or idx >= len(messages):
        return False
    if messages[idx].get("role") == "tool":
        return False
    prev = messages[idx - 1]
    if prev.get("role") == "assistant" and prev.get("tool_calls"):
        return False
    return True
```

而且在触发摘要前，Stage 1 优先把历史早期冗长的 `tool` 返回体替换成紧凑占位符——单测 `test_two_stage_compression_prunes_tools_before_llm` 专门验证了：**当免费裁剪已经能把 Token 压回预算内时，`aux_router.call_count` 必须严格等于 `0`！**

### 核心精讲 3：`tools.py` —— 动态 Schema 重写 + 安全工作区边界

为了让 `Mini-Hermes` 既能安全改代码，又不会产生跨工具幻觉，我们在 `ToolEntry.to_openai_schema()` 中复刻了 Hermes 的动态重写思想：

```python
# 摘自 mini_hermes/tools.py
def to_openai_schema(self, active_names: set[str]) -> dict[str, Any]:
    desc = self.description
    # 只有目标工具确实在当前活跃集合里时，才动态补上跨工具协同提示！
    if self.name == "search_files" and "read_file" in active_names:
        desc += " Follow up with `read_file` to inspect specific line ranges."
    if self.name == "patch_file" and "run_terminal" in active_names:
        desc += " Verify edits afterwards with `run_terminal` tests."
    ...
```

并且所有文件操作都强制通过 `ctx.resolve_safe_path()` 校验绝对路径，防止模型通过 `../../etc/passwd` 逃逸出工作区；`patch_file` 强制要求 `original.count(target) == 1`，避免模糊错改！

### 核心精讲 4：`agent.py` —— 每一轮都运行的不变量守护

打开 `MiniHermesAgent.run_turn()`，你会看到我们把 Hermes 最核心的三条运行时守护直接变成了**每轮必检的硬约束**：

1. **缓存指纹自检**：`if not self._verify_cache_prefix(): cache_intact = False` —— 任何意外篡改 `messages[0]` 都会立刻亮红灯！
2. **严格角色交替校验**：`validate_role_alternation(self.messages)` —— 杜绝 `user → user` 和孤儿 `tool`！
3. **预算耗尽宽限轮**：`while iterations < self.config.max_iterations or budget_grace_pending:` —— 最后一轮自动置 `active_tools = None` 并追加系统收尾提示，优雅交付总结！

同时，`run_turn()` 中展示了 **`/steer` 的合法落位**：在本轮所有 `tool` 消息追加完毕后，再把 `_steer_queue` 里的纠偏指令以独立 `user` 行入队；`delegate_task` 则创建全新的 `MiniHermesAgent` 子实例（`leaf_code` / `leaf_general`），强制剥离 `delegate_task` 与 `memory_manage`，并把 `parent_session_id` 记入同一份 SQLite 谱系库中。

---

## 10.3 11 项行为契约测试：像 Hermes 核心团队一样写测试

打开 [`tests/test_mini_hermes.py`](https://github.com/lihan0421/hermes-agent-tutorial/blob/main/tests/test_mini_hermes.py)，你会发现没有一个测试去死板地匹配「某段英文提示词是不是一字不差」，而是全部验证 **真正的行为契约**：

1. `test_prompt_cache_prefix_byte_stability` —— 即使中途写入新记忆，本会话全程发给模型的 System Prompt 必须完全一致。
2. `test_role_alternation_and_steer_injection` —— `/steer` 必须落在 `tool` 之后、序列严格合法为 `system → user → assistant → tool → user → assistant`。
3. `test_two_stage_compression_prunes_tools_before_llm` —— 免费裁剪够用时，绝不花钱调辅模型。
4. `test_two_stage_compression_never_splits_tool_pairs` —— 触发 LLM 摘要后，输出序列依然满足 `validate_role_alternation`。
5. `test_sqlite_fts5_session_search` —— `system_prompts` 自动去重为 1 行，FTS5 精确命中跨会话记录。
6. `test_memory_and_skill_closed_loop` —— 安全扫描拦截注入文本、`SKILL.md` 全文读取不截断、`.usage.json` 准确计数。
7. `test_code_agent_e2e_patch_and_verify` —— 端到端真改文件、真跑 `unittest` 通过并沉淀 `fix-pricing-discount` 技能。
8. `test_subagent_isolation_and_leaf_restrictions` —— 子代理独立 `session_id` 且绝不包含 `delegate_task` / `memory_manage`。
9. `test_iteration_budget_grace_call` —— 预算耗尽后触发恰好 1 次无工具的宽限收尾轮。
10. `test_tool_error_truncation_bound` —— 10KB 报错体被安全截断在 2,100 字符内。
11. `test_toolset_mode_switching_code_vs_general` —— `code` 与 `general` 模式工具集互斥清晰，且动态 Schema 提示准确生效。

---

## 10.4 进阶改造路线：如何把 `Mini-Hermes` 变成你的专属王牌 Agent？

拿到这个跑得通、测得全的骨架后，按你的目标方向逐个叠加「高杠杆模块」即可：

### 路线 A：打造成强力 **Code Agent**（对标 Claude Code / Codex / Pi）
1. **接入流式输出（SSE）**：在 `OpenAICompatTransport` 里把 `stream=True` 解析出来，实时把增量文本推给终端或 IDE。
2. **加 `execute_code` 工具**：起一个受限 Python 子进程或 QuickJS WASM 沙箱，通过 JSON-RPC/stdin-stdout 暴露 `tools.*` 回调，瞬间获得 Hermes 同款「零上下文膨胀」能力。
3. **升级 `patch_file` 为 V4A Diff + 模糊匹配**：直接参考 Hermes 的 [`tools/builtin/files/v4a.py`](https://github.com/NousResearch/hermes-agent/blob/04033c29c63/tools/builtin/files/v4a.py) 和 `fuzzy.py`。
4. **加 Git Worktree 并发沙箱与 LSP 诊断**：每个任务开独立 worktree，改完代码自动跑 `ruff` / `tsc` / `pytest` 反馈给下一轮。

### 路线 B：打造成 **个人全能通用 Agent**（对标 Hermes Desktop / 飞书&Telegram 助理）
1. **套上薄网关外壳**：接入 Telegram Bot API 或飞书长连接，第一天就把第 8 章的 **双重守卫**（`/stop`、`/approve` 穿透排队）和 **流式四契约** 实现进去。
2. **加 `CronScheduler`**：每小时/每天用独立会话 + `skip_memory=True` 跑晨间简报、竞品监控或仓库巡检。
3. **加 `Curator` 后台任务**：每隔 24 小时扫一遍 `.usage.json`，把 30 天没用过的自建技能移入 `skills/.archive/` 并打 `tar.gz` 快照。
4. **接入多端网页/MCP**：给常用 SaaS 工具（Notion/Calendar/GitHub）挂上 MCP 客户端，按 Profile 分桶记录信任状态。

### 路线 C：打造成 **团队级可靠执行平台**
1. 引入 **Fail-Closed `SecretScope`**（第 8.3 节），确保单进程多租户零串密。
2. 引入 Pi Durable 的 **意图先于副作用日志**（`ToolTask` replay policy），支持进程崩溃后从断点续跑。
3. 构建 **Eval 回归集**：把每次线上修好的经典 Case 固化成自动化 E2E 测例，换模型或改 Prompt 时一键 A/B 验收！

---

## 结语

回看整条旅程：从第 1 章的沙漏窄腰全景，到第 2 章的 `ProviderProfile`、第 3 章的 43 阶段 Turn Loop、第 4 章的 KV-Cache 与两阶段压缩、第 5 章的工具双轨与 `execute_code` RPC、第 6 章的 FTS5 + `SKILL.md` 闭环、第 7 章的子代理编排、第 8 章的网关双守卫与流式契约，再到第 9 章的 Hermes vs Pi 横评与第 10 章亲手跑通 `Mini-Hermes`。

现在你已经不只是「读懂了一个 Agent」，而是手里握着一张**经过顶级开源工程验证的建筑蓝图 + 一套能跑的钢结构地基**。打开你的编辑器，改掉 `mini_hermes/` 的第一行工具定义，去造属于你自己的 Agent 吧！
